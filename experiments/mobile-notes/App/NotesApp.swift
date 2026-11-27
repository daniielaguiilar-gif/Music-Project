import AVKit
import SwiftUI
import UIKit
import UniformTypeIdentifiers

@main
struct NotesApp: App {
    var body: some Scene { WindowGroup { NotesView() } }
}

@MainActor
struct NotesView: View {
    @StateObject private var recorder = Recorder()
    @State private var notes: [Note] = []
    @State private var title = ""
    @State private var text = ""
    @State private var attachments: [Attachment] = []
    @State private var sources: [String: URL] = [:]
    @State private var captureReport: CaptureReport?
    @State private var port = ""
    @State private var channel = 1
    @State private var kind = "audio"
    @State private var pending = false
    @State private var folderPicker = false
    @State private var videoPicker = false
    @State private var camera = false
    @State private var message: String?
    @State private var cloudStatus = ""
    @AppStorage("notesFolderBookmark") private var bookmark = Data()

    private let store = NoteStore(root: URL.documentsDirectory.appendingPathComponent("Notes", isDirectory: true))
    private var channels: Int { recorder.routes.first(where: { $0.id == port })?.channels ?? 1 }

    var body: some View {
        TabView {
            NavigationStack {
                Form {
                    Section("Audio input") {
                        Button("Scan audio inputs", action: scan).disabled(recorder.active || pending)
                        Picker("Input", selection: $port) {
                            Text("Choose an input").tag("")
                            ForEach(recorder.routes) { route in
                                Text(route.name).tag(route.id)
                            }
                        }.disabled(recorder.active || pending)
                        if channels > 1 {
                            Picker("Channel", selection: $channel) {
                                ForEach(1...channels, id: \.self) { Text("Channel \($0)").tag($0) }
                            }.disabled(recorder.active || pending)
                        }
                        if recorder.active {
                            Button("Stop recording", role: .destructive, action: stop)
                        } else {
                            Button("Record audio") { start("audio") }.disabled(port.isEmpty || pending)
                            Button("Add voice recording") { start("voice") }.disabled(port.isEmpty || pending)
                        }
                    }
                    Section("Note") {
                        TextField("Title", text: $title)
                        TextField("Text note", text: $text, axis: .vertical)
                        Button("Import video") { videoPicker = true }.disabled(recorder.active || pending)
                        if UIImagePickerController.isSourceTypeAvailable(.camera) {
                            Button("Record video") { camera = true }.disabled(recorder.active || pending)
                        }
                        ForEach(attachments) { Text($0.kind.capitalized) }
                        Button("Save note", action: save).disabled(attachments.isEmpty || recorder.active || pending)
                    }
                    Section("Saved notes") {
                        ForEach(notes) { note in
                            NavigationLink(note.title) { SavedNote(note: note, store: store) }
                        }
                    }
                }
                .navigationTitle("Notes")
            }.tabItem { Label("Notes", systemImage: "note.text") }

            NavigationStack {
                Form {
                    if let result = recorder.report {
                        ReportView(report: result)
                    } else {
                        Text("Record audio to see the input route, clock, buffer and signal levels.")
                    }
                    Button("Refresh inputs", action: scan).disabled(recorder.active || pending)
                    MIDIMappingView(record: midiRecord, stop: midiStop)
                }.navigationTitle("Hardware")
            }.tabItem { Label("Hardware", systemImage: "slider.horizontal.3") }

            NavigationStack {
                Form {
                    Button("Choose shared Notes folder") { folderPicker = true }.disabled(recorder.active || pending)
                    Button("Sync notes", action: sync).disabled(bookmark.isEmpty || recorder.active || pending)
                    if !cloudStatus.isEmpty { Text(cloudStatus) }
                }.navigationTitle("Storage")
            }.tabItem { Label("Storage", systemImage: "externaldrive") }
        }
        .task { reload() }
        .onChange(of: port) { _, _ in channel = 1 }
        .onReceive(recorder.$interrupted) { result in
            if let result {
                add(result.0, kind: kind)
                captureReport = result.1
                recorder.interrupted = nil
            }
        }
        .onReceive(recorder.$message) { if let error = $0 { message = error } }
        .fileImporter(isPresented: $folderPicker, allowedContentTypes: [.folder]) { result in
            do {
                let url = try result.get()
                let access = url.startAccessingSecurityScopedResource()
                defer { if access { url.stopAccessingSecurityScopedResource() } }
                bookmark = try url.bookmarkData(options: [], includingResourceValuesForKeys: nil, relativeTo: nil)
                sync()
            } catch { message = error.localizedDescription }
        }
        .fileImporter(isPresented: $videoPicker, allowedContentTypes: [.movie]) { result in
            do {
                let url = try result.get()
                let access = url.startAccessingSecurityScopedResource()
                defer { if access { url.stopAccessingSecurityScopedResource() } }
                try addVideo(url)
            } catch { message = error.localizedDescription }
        }
        .sheet(isPresented: $camera) {
            Camera { url in
                if let url {
                    do { try addVideo(url) } catch { message = error.localizedDescription }
                }
                camera = false
            }.ignoresSafeArea()
        }
        .alert("Music Project Notes", isPresented: Binding(get: { message != nil }, set: { if !$0 { message = nil } })) {
            Button("OK", role: .cancel) {}
        } message: { Text(message ?? "") }
    }

    private func scan() {
        do {
            try recorder.refresh()
            if !recorder.routes.contains(where: { $0.id == port }) { port = recorder.routes.first?.id ?? "" }
        } catch { message = error.localizedDescription }
    }

    private func start(_ next: String) {
        guard !pending, !recorder.active else { return }
        pending = true
        kind = next
        let input = port, selectedChannel = channel
        Task {
            defer { pending = false }
            do { try await recorder.start(input: input, channel: selectedChannel) }
            catch { message = error.localizedDescription }
        }
    }

    private func stop() {
        do {
            let (url, report) = try recorder.stop()
            add(url, kind: kind)
            captureReport = report
        } catch { message = error.localizedDescription }
    }

    private func midiRecord() { if recorder.active { stop() } else { start("audio") } }
    private func midiStop() { if recorder.active { stop() } }

    private func add(_ url: URL, kind: String) {
        let id = UUID().uuidString.lowercased()
        let file = id + "." + url.pathExtension.lowercased()
        attachments.append(Attachment(id: id, kind: kind, file: file))
        sources[file] = url
    }

    private func addVideo(_ url: URL) throws {
        let ext = url.pathExtension.lowercased()
        guard ["mov", "mp4", "m4v"].contains(ext) else {
            throw NoteError.invalid("Choose a MOV, MP4 or M4V video.")
        }
        let local = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + "." + ext)
        try FileManager.default.copyItem(at: url, to: local)
        add(local, kind: "video")
    }

    private func reload() {
        do { notes = try store.list() }
        catch { message = error.localizedDescription }
    }

    private func save() {
        do {
            let name = title.trimmingCharacters(in: .whitespacesAndNewlines)
            var note = Note(title: name.isEmpty ? "Untitled note" : name)
            note.text = text
            note.attachments = attachments
            note.diagnostic = captureReport
            try store.save(note, media: sources)
            for url in sources.values { try? FileManager.default.removeItem(at: url) }
            title = ""; text = ""; attachments = []; sources = [:]; captureReport = nil
            reload()
            if !bookmark.isEmpty { sync() }
        } catch { message = error.localizedDescription }
    }

    private func sync() {
        do {
            var stale = false
            let url = try URL(resolvingBookmarkData: bookmark, options: [],
                              relativeTo: nil, bookmarkDataIsStale: &stale)
            let access = url.startAccessingSecurityScopedResource()
            defer { if access { url.stopAccessingSecurityScopedResource() } }
            if stale { bookmark = try url.bookmarkData() }
            let result = try store.exchange(with: NoteStore(root: url))
            cloudStatus = "Copied \(result.sent) notes to the folder · received \(result.received)"
            reload()
        } catch { message = error.localizedDescription }
    }
}

struct ReportView: View {
    let report: CaptureReport
    func db(_ value: Float) -> String { value > 0 ? String(format: "%.1f dBFS", 20 * log10(value)) : "Silence" }
    var body: some View {
        Section("Capture diagnostic") {
            LabeledContent("Input", value: "\(report.route) · ch \(report.channel)")
            LabeledContent("Sample rate", value: "\(report.rate) Hz")
            LabeledContent("Session buffer", value: "\(report.expectedBuffer) frames")
            LabeledContent("Last callback", value: "\(report.callbackFrames) frames")
            LabeledContent("Frames received", value: "\(report.frames)")
            LabeledContent("Peak / RMS", value: "\(db(report.peak)) / \(db(report.rms))")
            LabeledContent("Near clipping", value: "\(report.nearClip)")
            Text(report.status)
        }
    }
}

struct SavedNote: View {
    let note: Note
    let store: NoteStore
    @State private var player: AVPlayer?
    var body: some View {
        Form {
            if !note.text.isEmpty { Text(note.text) }
            ForEach(note.attachments) { attachment in
                Button("Play \(attachment.kind)") {
                    if let directory = try? store.noteURL(note.id) {
                        player?.pause()
                        let next = AVPlayer(url: directory.appendingPathComponent(attachment.file))
                        player = next
                        next.play()
                    }
                }
            }
            if let player { VideoPlayer(player: player).frame(minHeight: 160) }
            if let report = note.diagnostic { ReportView(report: report) }
        }.navigationTitle(note.title).onDisappear { player?.pause() }
    }
}

struct Camera: UIViewControllerRepresentable {
    let finish: (URL?) -> Void
    func makeCoordinator() -> Coordinator { Coordinator(finish: finish) }
    func makeUIViewController(context: Context) -> UIImagePickerController {
        let picker = UIImagePickerController()
        picker.sourceType = .camera
        picker.mediaTypes = [UTType.movie.identifier]
        picker.delegate = context.coordinator
        return picker
    }
    func updateUIViewController(_ controller: UIImagePickerController, context: Context) {}
    final class Coordinator: NSObject, UINavigationControllerDelegate, UIImagePickerControllerDelegate {
        let finish: (URL?) -> Void
        init(finish: @escaping (URL?) -> Void) { self.finish = finish }
        func imagePickerControllerDidCancel(_ picker: UIImagePickerController) { finish(nil) }
        func imagePickerController(_ picker: UIImagePickerController,
                                   didFinishPickingMediaWithInfo info: [UIImagePickerController.InfoKey: Any]) {
            finish(info[.mediaURL] as? URL)
        }
    }
}
