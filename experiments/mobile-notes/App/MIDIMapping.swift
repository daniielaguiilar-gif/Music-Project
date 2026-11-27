import CoreMIDI
import SwiftUI

struct MIDISource: Identifiable {
    let id: MIDIEndpointRef
    let name: String
}

@MainActor
final class MIDIInput: ObservableObject {
    @Published var sources: [MIDISource] = []
    @Published var message = ""
    @Published var trigger = ""
    @Published var selected: MIDIEndpointRef = 0
    @Published var learn = ""
    @Published var bindings = UserDefaults.standard.dictionary(forKey: "noteMIDIBindings") as? [String: String] ?? [:]
    private var client = MIDIClientRef()
    private var port = MIDIPortRef()
    private var connected = MIDIEndpointRef()
    private var pressed = Set<String>()

    deinit {
        if port != 0 { MIDIPortDispose(port) }
        if client != 0 { MIDIClientDispose(client) }
    }

    func scan() {
        sources = (0..<MIDIGetNumberOfSources()).compactMap { index in
            let source = MIDIGetSource(index)
            var name: Unmanaged<CFString>?
            guard source != 0 else { return nil }
            MIDIObjectGetStringProperty(source, kMIDIPropertyDisplayName, &name)
            return MIDISource(id: source, name: name.map { $0.takeRetainedValue() as String } ?? "MIDI input \(index + 1)")
        }
    }

    func connect() {
        guard selected != 0 else { return }
        if client == 0 {
            let status = MIDIClientCreate("Music Project Notes" as CFString, nil, nil, &client)
            guard status == noErr else { message = "MIDI client error \(status)"; return }
        }
        if port == 0 {
            let status = MIDIInputPortCreateWithBlock(client, "Note controls" as CFString, &port) { [weak self] list, source in
                let endpoint = MIDIEndpointRef(truncatingIfNeeded: UInt(bitPattern: source))
                guard let offset = MemoryLayout<MIDIPacketList>.offset(of: \.packet) else { return }
                var packet = UnsafeRawPointer(list).advanced(by: offset).assumingMemoryBound(to: MIDIPacket.self)
                var messages: [(UInt8, UInt8, UInt8)] = []
                for _ in 0..<min(Int(list.pointee.numPackets), 64) {
                    let value = packet.pointee
                    if value.length >= 3 {
                        let (status, number, amount) = (value.data.0, value.data.1, value.data.2)
                        if [0x80, 0x90, 0xB0].contains(status & 0xF0) {
                            messages.append((status, number, amount))
                        }
                    }
                    packet = UnsafePointer(MIDIPacketNext(packet))
                }
                Task { @MainActor in
                    guard let self, self.connected == endpoint else { return }
                    for (status, number, amount) in messages { self.receive(status, number, amount) }
                }
            }
            guard status == noErr else { message = "MIDI port error \(status)"; return }
        }
        if connected != 0 { MIDIPortDisconnectSource(port, connected) }
        connected = 0
        pressed.removeAll()
        learn = ""
        let result = MIDIPortConnectSource(port, selected, UnsafeMutableRawPointer(bitPattern: Int(selected)))
        if result == noErr { connected = selected }
        message = result == noErr ? "Listening for MIDI" : "MIDI connection error \(result)"
    }

    private func receive(_ status: UInt8, _ number: UInt8, _ amount: UInt8) {
        let kind = status & 0xF0
        let channel = (status & 0x0F) + 1
        let type = kind == 0xB0 ? "CC" : "Note"
        var uid: Int32 = 0
        MIDIObjectGetIntegerProperty(connected, kMIDIPropertyUniqueID, &uid)
        let key = "\(uid)/\(type)/\(channel)/\(number)"
        message = "\(type) \(number) · channel \(channel) · value \(amount)"
        if kind == 0x80 || amount == 0 { pressed.remove(key); return }
        guard pressed.insert(key).inserted else { return }
        if !learn.isEmpty {
            bindings = bindings.filter { $0.value != learn }
            bindings[key] = learn
            UserDefaults.standard.set(bindings, forKey: "noteMIDIBindings")
            learn = ""
        } else if let action = bindings[key] {
            // Deliver repeated presses as distinct events.
            trigger = action + "/" + UUID().uuidString
        }
    }
}

@MainActor
struct MIDIMappingView: View {
    let record: () -> Void
    let stop: () -> Void
    @StateObject private var input = MIDIInput()

    var body: some View {
        Section("MIDI mapping") {
            Button("Scan MIDI", action: input.scan)
            Picker("MIDI input", selection: $input.selected) {
                Text("Choose a port").tag(MIDIEndpointRef(0))
                ForEach(input.sources) { Text($0.name).tag($0.id) }
            }
            Button("Connect MIDI", action: input.connect).disabled(input.selected == 0)
            Button("Learn Record") { input.learn = "record" }
            Button("Learn Stop") { input.learn = "stop" }
            if !input.learn.isEmpty { Text("Press the hardware button for \(input.learn).") }
            if !input.message.isEmpty { Text(input.message) }
        }
        .onChange(of: input.trigger) { _, action in
            if action.hasPrefix("record/") { record() }
            if action.hasPrefix("stop/") { stop() }
        }
    }
}
