# Audio arrangement desktop experiment

2026-11-25. MP-006/007/008/011/031. Computer-keyboard MIDI and physical device testing remain deferred. Tkinter desktop experiment over the existing Python Store and C++ audio-only renderer; not production UI or framework selection.

A workspace snapshot pins an arrangement snapshot, track identities and controls, clip-to-track memberships, and parent workspace. Adds named tracks, track assignment, volume, linear balance pan, mute and solo (mute wins); derived render state does not alter the workspace or original clip gains. Waveform extrema come from actual selected source samples. UI supports projectless sessions, explicit snapshot reopening, back/forward through current navigation path, import WAV, click selection, numeric move/trim/split/duplicate, remove clip, assign track, apply track controls and stereo export with clipping count. Every applied edit saves an immutable workspace. Existing exports protected by underlying renderer.

## Run
From repository root with Python 3/Tk and C++17 compiler:
```
g++ -std=c++17 -O2 -Wall -Wextra -Werror experiments/audio-arrangement/worker.cpp -o arrangement-worker
python experiments/arrangement-ui/desktop.py --store ./local-session-store --worker ./arrangement-worker
```
Use --snapshot plus a saved workspace digest to reopen directly. Linux virtual display checks:
```
xvfb-run -a python experiments/arrangement-ui/checks.py ./arrangement-worker -v
```

## Evidence
Six unittest cases passed (0.371 s) under Xvfb with Tk 8.6 on Linux using prior native arrangement worker. Tests: exact rendered track gain/pan, mute/solo precedence, membership after split/duplicate/remove and earlier snapshots, assign and measured waveform extrema, invalid track controls, actual Tk window and generated pointer click selection plus mixer apply/back/forward/render. Exact local tested blobs matched commits: workspace.py a2cfe3446b5c566f6fd0ca1d142aa4bf0055c122; desktop.py 5aae4316304cb96acd41fa87dca0e8d8763deadb; checks.py 2195fdd76783941c7e4b007a4f079a58cd46877b. Local dependencies matched known committed arrangement.py, worker.cpp, engine.hpp, slice.py hashes. No new physical device or native OS builds.

## Limitations
Offline editor, no playback/recording or physical MIDI, no keyboard MIDI integration. Generated short fixtures; GUI smoke test is not exhaustive interaction testing, file dialog workflows not tested end-to-end. Mono 48 kHz PCM16 source, stereo export, 30-second span, 16 tracks/sources and 64 clips. Numeric sample positions, no drag/resize, no track renaming/reordering/delete, no time zoom, no live meters, no inserts/buses or real-time mixer. Linear pan/balance candidate, not equal-power. Synchronous file reads/render may block GUI; waveform recomputes on redraw, no caching. No session browser or durable current-head index: copy digest to reopen. Navigation forward stack is process-local. Controls only saved upon Apply track; no unsaved control prompt. Source dependency integrity inherited, full schema and history closure unverified. Derived snapshots created for render, even if export fails; no GC. No crash-safe atomic export, concurrent edits, native audio device or actual Windows/macOS GUI verification. Next: reduce interaction friction, cached waveforms, persistent session browser and explicit audio playback/capture path. MP-006 remains partial.

## Workflow increment — browser, dragging and exports

Run the improved editor with `python experiments/arrangement-ui/workflow.py --store ./local-session-store --worker ./arrangement-worker`. Open snapshot now lists saved session branch tips with track/clip counts rather than requiring a digest. Branch tips are discovered from valid immutable snapshots; no mutable head index or deletion. Horizontal clip dragging previews position in the status line, commits one move on release, retains source and track, and supports earlier state navigation. Bounded LRU waveform cache uses media digest, source offset/length and bin count. Single background export worker pins workspace digest, allows history navigation while rendering, blocks edits/new sessions until completion, reports success/failure on UI thread, and prevents close while exporting. No device or keyboard MIDI work.

Linux Xvfb: all six original editor tests passed (0.308 s) and four new `xvfb-run -a python experiments/arrangement-ui/workflow_checks.py ./arrangement-worker -v` cases passed (0.347 s): branch catalog with corrupt file rejection, cache hit/eviction, actual generated mouse drag with one commit on release, background export of pinned snapshot while navigating. Exact tested blobs: desktop.py bed0ef0043006636bf8049e7e18ec74f0e19277c; workflow.py acec8f0a28a1491a0506a5f9ffb7d2f4d9f2b0c6; workflow_checks.py edcde2e8f4ebee0e9083bfaf5890289ca31e2972. No new platform build. Catalog scans all snapshots and revalidates media synchronously; session names still abbreviated IDs, branch labels not user-defined, corruption handling not full schema hardening. Cache is in-memory, no persistent thumbnail or resize debouncing. Drag is horizontal with numeric preview, not graphical ghost, edge resize, cross-track dragging or snapping. Startup still creates session by default; no current-head transaction or export cancellation, no concurrent edit support. Export inherits exclusive-create but not atomic failure cleanup. UI responsiveness verified by navigation while exporting a small fixture, no load benchmark. No live audio playback or recording.

## Simulated native transport

The workflow editor can prepare the currently open immutable workspace in the native session engine. Play, Stop and frame-based Seek are available with the optional bridge library. The status displays the engine's position and playback state. Stop uses the native priority command and returns to frame zero. Changing the workspace cancels scheduled playback and releases the old session.

Linux build and run, using the arrangement worker built above:

```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -shared -fPIC experiments/session-io/bridge.cpp -o libsession.so
python experiments/arrangement-ui/workflow.py --store ./local-session-store --worker ./arrangement-worker --transport-library ./libsession.so
python experiments/arrangement-ui/transport_checks.py ./libsession.so -v
```

Import a WAV, enter a frame and click Seek or press Enter, then click Play. The simulated transport processes stereo blocks on a Tk timer and discards the output. It opens no audio device and provides no real-time timing guarantee. Automated checks use real native samples and editor handlers with mocked Tk controls and scheduling. A graphical smoke test and audible playback are outstanding.

## Native output adapter

Build the optional JUCE session bridge with a compatible local JUCE checkout. Add `-DMP_ENABLE_ASIO=ON` for Windows ASIO evaluation after checking the applicable terms.

```sh
cmake -S experiments/session-io -B build-session -DMP_BUILD_OUTPUT=ON -DMP_JUCE_SOURCE=/path/to/JUCE
cmake --build build-session --config Release
ctest --test-dir build-session -C Release --output-on-failure
```

Use the existing [device diagnostic](../device-diagnostic/README.md) to list exact API and output device names. Launch the editor with the native bridge shared library for Windows (`session_bridge.dll`):

```sh
python experiments/arrangement-ui/workflow.py --store ./local-session-store --worker ./arrangement-worker --transport-library /path/to/session_bridge --output-api "API name" --output-device "Device name" --output-buffer 256
```

Play or Seek opens only the named output. This increment requires stereo channels 1 and 2 at 48 kHz and a buffer within the engine limit. The app prefers the requested buffer and accepts the negotiated size. It opens no input and uses no default output fallback. The native callback renders audio while the editor polls transport status. A reported device fault mutes the callback and closes the stream on the next poll. Press Play to reopen it explicitly. Snapshot changes and editor shutdown release the stream before freeing the session. The original simulated mode remains available with only `--transport-library`. Audible playback and physical disconnect behavior still require hardware verification.

## Playground step transfer

The Creative Dock’s Playground Sequencer holds a separate 16-step draft. Its Sample, Notes and Chord rows create MIDI notes 36, 60 and 60/64/67 respectively. Add a MIDI track with the Arrangement `+` button, switch the Dock to Playground, select steps, choose the destination MIDI track and select **Transfer to project**. The generated format-0 MIDI source is placed at the current playhead and becomes a normal MIDI region in a new immutable workspace snapshot.

The draft remains in Playground after transfer. Each region records a `playground-step-sketch` origin containing the selected row/step positions and the project tempo used to encode the MIDI source. The initial note choices and one-bar format are prototype defaults. The arrangement timeline displays the resulting MIDI region, while MIDI instrument playback remains outside this increment.

Run the generated persistence coverage with:

```
python experiments/arrangement-ui/device_checks.py -v
```

## Internal arrangement mix capture

In the Creative Dock’s **Project** context, expand Capture and choose **Internal arrangement mix**. The same action is available from the Capture menu. It renders the currently saved arrangement through the offline playback graph, without opening an audio device, then creates a muted `Internal Mix N` audio track in a new immutable workspace revision. The captured clip records the source workspace, exact generated stereo WAV and frame count; the original workspace and source media remain unchanged.

The destination begins muted so the captured mix cannot double the project’s playback. It can be unmuted after balancing or muting the source tracks. This action renders a saved arrangement state; it does not record live computer output, hardware monitoring or a retrospective buffer.

Run its generated integration coverage from the repository root:

```
g++ -std=c++17 -O2 -Wall -Wextra -Werror -fPIC -shared experiments/session-io/bridge.cpp -o session_bridge.so
python experiments/arrangement-ui/internal_capture_checks.py ./session_bridge.so -v
```
