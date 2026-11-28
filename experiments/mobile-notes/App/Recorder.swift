import AVFoundation
import Combine
import Foundation

struct AudioRoute: Identifiable {
    let id: String
    let name: String
    let channels: Int
}

// The input tap copies into a bounded queue. Only the writer queue writes files or accumulates statistics.
final class CaptureWriter: @unchecked Sendable {
    let url: URL
    private let queue = DispatchQueue(label: "notes.capture.writer")
    private let slots = DispatchSemaphore(value: 8)
    private let file: AVAudioFile
    private let mono: AVAudioFormat
    private var frames = 0, callbackFrames = 0, nearClip = 0
    private var peak: Float = 0
    private var sum = 0.0
    private var error: Error?

    init(url: URL, rate: Double) throws {
        self.url = url
        guard let mono = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 1) else {
            throw NoteError.invalid("Unsupported sample rate")
        }
        self.mono = mono
        file = try AVAudioFile(forWriting: url, settings: [
            AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: rate, AVNumberOfChannelsKey: 1,
            AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true, AVLinearPCMIsNonInterleaved: false
        ], commonFormat: .pcmFormatFloat32, interleaved: false)
    }

    func append(_ input: AVAudioPCMBuffer, channel: Int) {
        guard slots.wait(timeout: .now()) == .success else {
            // Keep the queue bounded and report any missing blocks when the take ends.
            markOverflow()
            return
        }
        guard let source = input.floatChannelData,
              channel < Int(input.format.channelCount),
              let buffer = AVAudioPCMBuffer(pcmFormat: mono, frameCapacity: input.frameLength),
              let destination = buffer.floatChannelData?[0] else {
            slots.signal()
            markOverflow()
            return
        }
        buffer.frameLength = input.frameLength
        destination.update(from: source[channel], count: Int(input.frameLength))
        queue.async { [self] in
            defer { slots.signal() }
            guard error == nil else { return }
            do {
                try file.write(from: buffer)
                callbackFrames = Int(buffer.frameLength)
                frames += callbackFrames
                guard let samples = buffer.floatChannelData?[0] else { return }
                for index in 0..<callbackFrames {
                    let absolute = abs(samples[index])
                    peak = max(peak, absolute)
                    sum += Double(absolute) * Double(absolute)
                    if absolute >= 0.999 { nearClip += 1 }
                }
            } catch { self.error = error }
        }
    }

    private let overflowLock = NSLock()
    private var overflow = false
    private func markOverflow() {
        if overflowLock.try() {
            overflow = true
            overflowLock.unlock()
        }
    }

    func report(route: String, channel: Int, expected: Int, status: String) throws -> CaptureReport {
        try queue.sync {
            if let error { throw error }
            guard frames > 0 else { throw NoteError.invalid("No audio frames arrived") }
            overflowLock.lock()
            let dropped = overflow
            overflowLock.unlock()
            return CaptureReport(route: route, channel: channel, rate: Int(mono.sampleRate),
                expectedBuffer: expected, callbackFrames: callbackFrames, frames: frames,
                peak: peak, rms: Float(sqrt(sum / Double(frames))), nearClip: nearClip,
                status: dropped ? "Dropped input blocks" : status)
        }
    }
}

@MainActor
final class Recorder: ObservableObject {
    @Published var routes: [AudioRoute] = []
    @Published var active = false
    @Published var report: CaptureReport?
    @Published var interrupted: (URL, CaptureReport)?
    @Published var message: String?
    private let session = AVAudioSession.sharedInstance()
    private var engine: AVAudioEngine?
    private var writer: CaptureWriter?
    private var route = ""
    private var channel = 0
    private var expected = 0
    private var observers: [NSObjectProtocol] = []

    init() {
        let center = NotificationCenter.default
        observers = [AVAudioSession.interruptionNotification, .AVAudioEngineConfigurationChange].map { name in
            center.addObserver(forName: name, object: nil, queue: .main) { [weak self] note in
                if name == AVAudioSession.interruptionNotification,
                   let kind = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                   kind != AVAudioSession.InterruptionType.began.rawValue { return }
                Task { @MainActor in
                    guard let self, self.active else { return }
                    if name == .AVAudioEngineConfigurationChange,
                       note.object as? AVAudioEngine !== self.engine { return }
                    do { self.interrupted = try self.stop(status: "Interrupted") }
                    catch { self.message = error.localizedDescription }
                }
            }
        }
    }

    deinit {
        for observer in observers { NotificationCenter.default.removeObserver(observer) }
    }

    func refresh() throws {
        guard !active else { return }
        try session.setCategory(.playAndRecord, mode: .measurement, options: [.defaultToSpeaker])
        try session.setActive(true)
        routes = (session.availableInputs ?? []).map {
            AudioRoute(id: $0.uid, name: $0.portName, channels: max(1, $0.channels?.count ?? 1))
        }
    }

    func start(input id: String, channel requested: Int) async throws {
        guard !active, await AVAudioApplication.requestRecordPermission() else {
            throw NoteError.invalid("Allow microphone access in Settings to record")
        }
        try refresh()
        guard let port = session.availableInputs?.first(where: { $0.uid == id }) else {
            throw NoteError.invalid("Select an available input")
        }
        try session.setPreferredInput(port)
        let engine = AVAudioEngine()
        let node = engine.inputNode
        let format = node.outputFormat(forBus: 0)
        guard let current = session.currentRoute.inputs.first,
              current.uid == id,
              format.channelCount > 0, format.sampleRate > 0,
              format.commonFormat == .pcmFormatFloat32, !format.isInterleaved,
              requested > 0, requested <= Int(format.channelCount) else {
            throw NoteError.invalid("The selected input or channel is unavailable in the active route")
        }
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".wav")
        let writer = try CaptureWriter(url: url, rate: format.sampleRate)
        node.installTap(onBus: 0, bufferSize: 256, format: format) { buffer, _ in
            writer.append(buffer, channel: requested - 1)
        }
        do { try engine.start() }
        catch {
            node.removeTap(onBus: 0)
            try? FileManager.default.removeItem(at: url)
            throw error
        }
        self.engine = engine
        self.writer = writer
        route = current.portName
        channel = requested
        expected = Int((session.ioBufferDuration * format.sampleRate).rounded())
        report = nil
        active = true
    }

    func stop(status: String = "Completed") throws -> (URL, CaptureReport) {
        guard let engine, let writer else { throw NoteError.invalid("No active recording") }
        active = false
        engine.inputNode.removeTap(onBus: 0)
        engine.stop()
        self.engine = nil
        self.writer = nil
        try? session.setActive(false, options: [.notifyOthersOnDeactivation])
        do {
            let result = try writer.report(route: route, channel: channel, expected: expected, status: status)
            report = result
            return (writer.url, result)
        } catch {
            try? FileManager.default.removeItem(at: writer.url)
            throw error
        }
    }
}
