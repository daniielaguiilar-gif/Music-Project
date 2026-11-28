import Foundation

let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let local = NoteStore(root: root.appendingPathComponent("local"))
let cloud = NoteStore(root: root.appendingPathComponent("shared"))
let url = root.appendingPathComponent("fixture.wav")
let bytes = Data([82, 73, 70, 70])
try bytes.write(to: url)
let id = UUID().uuidString.lowercased()
let item = Attachment(id: id, kind: "audio", file: id + ".wav")
var note = Note(title: "iPhone fixture")
note.text = "Cross-device note"
note.attachments = [item]
try local.save(note, media: [item.file: url])
let first = try local.exchange(with: cloud)
let second = try local.exchange(with: cloud)
let listed = try cloud.list()
let imported = try local.list().first { $0.title == "Windows fixture" }
let incoming = try Data(contentsOf: local.noteURL(imported!.id).appendingPathComponent(imported!.attachments[0].file))
let stored = try Data(contentsOf: cloud.noteURL(note.id).appendingPathComponent(item.file))
precondition(first.sent == 1 && first.received == 1 && second.sent == 0)
precondition(listed.contains { $0.text == note.text } && stored == bytes && incoming == Data("Windows voice".utf8))
print(note.id)
