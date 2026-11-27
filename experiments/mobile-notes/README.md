# Music Project Notes for iPhone and iPad

This first iOS/iPadOS 17+ slice has a local notes library, phone or selected USB audio input, one-channel recordings, text, additional voice recordings, video capture/import, device diagnostics, and MIDI Learn for Record and Stop. A Windows Notes view reads and writes the same media format. See [shared note format](../shared-notes/README.md).

On an Xcode host with XcodeGen, run `xcodegen generate` in this folder and open `MusicProjectNotes.xcodeproj`. The CI target compiles for the iOS Simulator. Running on a physical iPhone requires a signed build and a provisioning path. The iPhone setup does not add a macOS desktop app target.

1. In **Notes**, scan audio inputs, select the phone microphone or the USB audio interface, and pick the input channel iOS exposes. Start and stop a recording. Text, voice and video can accompany the take. Save and reopen it under Saved notes.
2. In **Hardware**, inspect the actual sample rate, session buffer duration expressed in frames, observed callback size, captured frames and signal levels. Scan MIDI and learn Record or Stop from a connected MIDI source.
3. In **Storage**, select a dedicated Notes folder from an iOS Files provider. Choose that same cloud-backed directory in Windows **Notes** and run Sync notes on both devices. The Windows view can attach the most recent Arrangement recording or import media files.

The phone selects one input channel per take from the observed route. Multichannel simultaneous capture, desktop visual mapping/effects parity, hardware send-point controls and physical Model 12 verification are open. CoreMIDI currently observes short note and CC messages and maps them to note capture actions. Video recording uses the phone camera. Neither audio device calls nor routing are imported from the desktop app. Diagnostic buffer figures are the values iOS delivers, which can differ from the input tap request.
