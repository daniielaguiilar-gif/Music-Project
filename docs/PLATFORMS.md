# Platform evaluation matrix (MP-002)

Status: candidate targets and design criteria; versions below are provisional test targets, not verified minimum supported versions.

| Target | Candidate baseline | File access and packaging | Audio and verification |
| --- | --- | --- | --- |
| Windows | Windows 11 x64 | User-selected vault directory; portable export; installer/signing evaluation | Standard OS audio initially; investigate ASIO and USB separately; test device selection, dropout and restart |
| macOS | macOS 14+ Apple silicon, Intel feasibility separate | User-selected directory; sandbox permissions and app signing to evaluate | CoreAudio and USB interface; investigate AU/VST host requirements separately |
| iPhone/iPad | iOS/iPadOS 17+ as evaluation candidate | App-local vault, Files import/export, document picker; permissions and packaging through Apple tooling | Microphone permission, audio session interruption, routes, touch latency; test on physical phone; no assumed desktop plugin equivalence |
| Android | Android 13+ as evaluation candidate, lower priority until user needs established | App-local storage, system document picker; packaging/signing evaluation | Microphone permission, route/latency variability, interruption handling on physical device |
| Browser prototype | Current major desktop/mobile browsers | Temporary prototype data only unless durable persistence and export tested; browser storage eviction must be considered | Web audio for audition experiments only; measure mobile lifecycle behavior; not a commitment to production browser architecture |

Shared requirements: stable IDs, immutable media, pinned references, offline reopen, export/import, durable revision history, accessible touch/keyboard interaction, and identical domain semantics across devices. Interface parity is not required; mobile is a genuine creation surface, not just a viewer.

## Evaluation approach

- Compare a web-based shared UI with native desktop/mobile adapters, a cross-platform native UI, and a shared domain core with platform-specific shells. Use the same fixture scenarios and measure startup, capture friction, file durability, offline behavior, export, packaging, accessibility, and audio latency.
- Separate core tests from device tests. A Linux or hosted runner can verify portable domain logic; it cannot establish real Windows/macOS/iOS/Android behavior or low-latency audio.
- Begin with synthetic generated fixtures. Test local directory permissions, unavailable storage, disk-full handling, app interruption, microphone denial and backup restore on each supported platform.
- Synchronization is not required to prove offline creation. Export/import must not destroy provenance; future sync should preserve concurrent divergent paths and surface conflicts. Do not adopt a hosted storage service or require a paid account without owner approval.
- Defer plugin hosting and real-time multichannel routing until a tested native audio path exists. Identify licensing and distribution constraints before selecting SDKs.

Open decisions: actual minimum OS versions, first mobile target (iOS is the initial evaluation priority), desktop/mobile stack, signing and distribution, sync topology, hardware test availability. No platform binaries or device tests exist yet.

## Owner clarification: reduced mobile toolset

Mobile is deliberately substantially lighter than desktop, centered on access to creative material and a reduced but genuine DAW capability set. Prioritize browsing/audition, scratchpads, quick capture and portable sketches; exact subset is open. Preserve full desktop state on unsupported devices, show availability and rendered fallbacks, and keep offline edits/provenance recoverable. See [workflow discovery](WORKFLOW_DISCOVERY.md). No device testing or sync implementation yet.
