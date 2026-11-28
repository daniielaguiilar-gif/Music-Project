import Foundation

struct Attachment: Codable, Identifiable {
    var id = UUID().uuidString.lowercased()
    let kind: String
    let file: String
}

struct MediaAnchor: Codable {
    let item: String
    let attachment: String
    let milliseconds: Int
}

struct Note: Codable, Identifiable {
    var id = UUID().uuidString.lowercased()
    var created = ISO8601DateFormatter().string(from: .now)
    var title: String
    var text = ""
    var attachments: [Attachment] = []
    var diagnostic: CaptureReport?
    var room: String?
    var anchor: MediaAnchor?
}

struct CaptureReport: Codable {
    let route: String
    let channel: Int
    let rate: Int
    let expectedBuffer: Int
    let callbackFrames: Int
    let frames: Int
    let peak: Float
    let rms: Float
    let nearClip: Int
    let status: String
}

enum NoteError: LocalizedError {
    case invalid(String)
    var errorDescription: String? {
        switch self { case .invalid(let message): return message }
    }
}

// Each saved note is an immutable directory. Copy through staging and publish the
// manifest last so another device can ignore incomplete cloud downloads.
struct NoteStore {
    let root: URL
    private let fm = FileManager.default

    static func validID(_ id: String) -> Bool {
        UUID(uuidString: id)?.uuidString.lowercased() == id
    }

    func noteURL(_ id: String) throws -> URL {
        guard Self.validID(id) else { throw NoteError.invalid("Invalid note ID") }
        return root.appendingPathComponent(id, isDirectory: true)
    }

    func list() throws -> [Note] {
        try fm.createDirectory(at: root, withIntermediateDirectories: true)
        return try fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
            .filter { Self.validID($0.lastPathComponent) }
            .compactMap { try? read($0) }.sorted { $0.created > $1.created }
    }

    func read(_ directory: URL) throws -> Note {
        let manifest = directory.appendingPathComponent("note.json")
        let note = try JSONDecoder().decode(Note.self, from: Data(contentsOf: manifest))
        guard note.id == directory.lastPathComponent, Self.validID(note.id),
              (!note.attachments.isEmpty || !note.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty) else { throw NoteError.invalid("Invalid note manifest") }
        var filenames = Set<String>()
        for attachment in note.attachments {
            let parts = attachment.file.split(separator: ".")
            guard ["audio", "voice", "video", "file"].contains(attachment.kind),
                  Self.validID(attachment.id), parts.count == 2, String(parts[0]) == attachment.id,
                  parts[1].allSatisfy({ $0.isASCII && ($0.isLetter || $0.isNumber) }),
                  filenames.insert(attachment.file).inserted,
                  fm.fileExists(atPath: directory.appendingPathComponent(attachment.file).path)
            else { throw NoteError.invalid("Incomplete or invalid note attachment") }
        }
        return note
    }

    func save(_ note: Note, media: [String: URL]) throws {
        try fm.createDirectory(at: root, withIntermediateDirectories: true)
        let final = try noteURL(note.id)
        if fm.fileExists(atPath: final.path) { throw NoteError.invalid("This note already exists") }
        let staging = root.appendingPathComponent(".\(note.id)-\(UUID().uuidString)", isDirectory: true)
        try fm.createDirectory(at: staging, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: staging) }
        for attachment in note.attachments {
            guard let source = media[attachment.file] else { throw NoteError.invalid("Attachment is missing") }
            try fm.copyItem(at: source, to: staging.appendingPathComponent(attachment.file))
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        try encoder.encode(note).write(to: staging.appendingPathComponent("note.json"), options: .atomic)
        try fm.moveItem(at: staging, to: final)
    }

    func exchange(with other: NoteStore) throws -> (sent: Int, received: Int) {
        let local = try list()
        let remote = try other.list()
        var sent = 0, received = 0
        for note in local where !fm.fileExists(atPath: try other.noteURL(note.id).path) {
            try copy(note, to: other)
            sent += 1
        }
        for note in remote where !fm.fileExists(atPath: try noteURL(note.id).path) {
            try other.copy(note, to: self)
            received += 1
        }
        return (sent, received)
    }

    private func copy(_ note: Note, to other: NoteStore) throws {
        let directory = try noteURL(note.id)
        let media = Dictionary(uniqueKeysWithValues: note.attachments.map {
            ($0.file, directory.appendingPathComponent($0.file))
        })
        try other.save(note, media: media)
    }
}
