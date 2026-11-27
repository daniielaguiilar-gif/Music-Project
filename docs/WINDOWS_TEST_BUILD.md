# Music Project Windows recording test

Extract the entire **MusicProject-Windows-x64** ZIP and open **MusicProject.exe** from the extracted folder. The build is for private evaluation and is unsigned. It uses your existing Tascam Model 12 Windows driver. Keep all extracted files together.

1. Close Ableton. Connect the Model 12 by USB and set channel 1 to **LIVE** with a signal source plugged in. Set monitor volume low.
2. Open **Audio Settings**, click **Scan devices**, and choose **ASIO / Model Mixer ASIO** under **Recording input**. Choose either the Model 12 or the monitor under **Playback output**. The app shows the detected sample rate and preferred buffer, including which rates and buffer sizes it can use. Keep the detected rate and **Driver default**, or choose other supported settings, then click **Apply**.
3. Click **Record input 1**. Wait until the window says **Recording input 1**, make a recognizable sound, then click **Stop recording**. Arrangement takes can run for up to 30 seconds. The app records at 44.1 or 48 kHz using your selected audio settings, with software input monitoring off.
4. Wait for the clip to appear. The app places the take at frame 0 on the selected track. For Model 12 playback through mixer strips 1 and 2, route the USB returns to your monitors and set those strips to **PC**. For HDMI or DisplayPort playback, choose the monitor endpoint listed under Windows Audio, often named after the display with NVIDIA High Definition Audio in parentheses. Start with the detected rate or 48000 Hz and Driver default. Click **Play** and listen for the recorded sound and any dropouts.
5. After a clean take, stop playback, return channel 1 to **LIVE**, and choose **New session**. Record a disposable take and disconnect USB after a few seconds. Check whether a shorter take appears with an **interrupted** status. Reconnect, scan again in Audio Settings, and apply the device to replay it.

If Windows blocks the executable or the device is missing, report the exact message. Include the app revision from BUILD-REVISION.txt and the device name, without sharing audio unless you choose to. Local sessions are stored under `%LOCALAPPDATA%\MusicProject\sessions`. Close the app normally before replacing the extracted program folder.


## Audio diagnostics

Open **Diagnostics** and run the input test to log the selected and negotiated settings, samples per callback, total capture frames, and build revision. You can select a previous result, copy it, or repeat its settings. Reports live in the local sessions directory and contain text only. Test audio uses the existing local recording store and is not placed on the arrangement by this command.

Original takes preserve the device sample rate. The arrangement clock remains at 48 kHz, and the prototype converts audio as needed for placement and playback. Conversion uses linear interpolation for this test build.

## Hardware compatibility tests

Open **Hardware Settings → Control mapping**. The profile picker lists panel groups and opens the manufacturer's diagram. Choose the profile for the connected unit, click **Scan MIDI**, select the MIDI input and click **Connect**. These are MIDI ports. Audio input and output remain configured in Audio Settings.

- **Model 12:** Enter DAW Control mode and select an MCU-capable profile per Tascam's manual. Close Ableton so its control-surface setup releases the port. Move a fader and press Play and Stop one at a time. Confirm that the app shows distinct MIDI messages. Learn Play and Stop on a disposable arrangement and verify that each press triggers the corresponding action. Learn a fader onto **Selected track volume**, move it, and click **Apply track** to save that value. Return the Model 12 to normal mixer operation before repeating microphone or audio tests.
- **MiniNova:** Connect its MIDI port. Check a key, Mod wheel, Pitch wheel, and each relevant Perform control or pad in the mode you use. Observe which controls deliver MIDI before binding them. The internal synth audio still needs an audio cable into the interface for audio recording.
- **KeyLab:** Select your KeyLab port and its DAW or User mode. Check keys, pads, transport and at least one fader or encoder. The current profile is a family reference. The exact panel depends on your model and generation.
- **Microphone:** Open **Hardware Settings → Microphones**. Connect the microphone to interface input 1 and run the test with a quiet gap and spoken phrase. Review peak and RMS levels and the count of near-full-scale samples. Compare a quiet input with a clear spoken phrase. The report measures the routed signal and cannot identify an analog microphone model or supply requirements.

Mappings are saved locally per reported MIDI port and require that port to be connected. This test covers incoming Note, CC and Pitch Bend messages. Full MCU/HUI handshakes, motor/LED feedback, bank navigation and record-arm integration require separate tests.

## Private build updates

Use **Help → Scan for updates** from the arrangement window. To authenticate to the private repository, install [GitHub CLI](https://cli.github.com/) and sign in to the account that can access Music-Project using `gh auth login`. The app uses that existing login. It checks on startup and periodically while open. If an update is found, approve the download and launch. The app checks GitHub's artifact SHA-256 and installs the new build alongside earlier builds. Sessions remain in the same local directory. This build does not run an updater while Music Project is closed.

## Visual mapping and effects audition

In **Hardware Settings → Control mapping**, choose Tascam Model 12, KeyLab 49, or MiniNova, then connect its MIDI port. On Windows the Model 12 DAW-control input is **MIDIIN2 (Model 12 MIDI)**. Choose a specific arrangement track or a test effect in **Control target**, click the on-screen control, then move its physical counterpart. The visual control follows incoming MIDI after learning. Use **Apply track volumes** to save the pending levels to their assigned tracks. The existing **Selected track volume** action follows the arrangement's active track. The Model 12 has stereo strips 7/8 and 9/10. Its analog GAIN, EQ and COMP controls can affect audio without transmitting MIDI. The KeyLab layout is a common 49-key fader reference. MiniNova uses visual knobs instead of faders.

Choose **Test input gain**, **Test EQ high shelf**, or **Test compressor threshold** as the target. After moving the learned control, open **Effects test**, compare the displayed dry and processed levels, and use **Hear dry** and **Hear processed**. Audition renders a short test sound using the current settings. The processors are diagnostic implementations and do not affect the arrangement effects chain.

To test the Model 12's actual EQ or compressor, set channel 1 to LIVE and feed it the same external signal for each pass. On the mixer, compare **MTR/USB SEND POINT → PRE COMP** with **POST COMP** for compression or **POST EQ** for EQ and compression. Open **Effects test → Measure hardware input 1** for each pass and compare the resulting Diagnostics reports. Use **Record input 1** in Arrangement to keep an audible take of each pass. The mixer controls its own analog processing and USB routing. Restore the preferred send point when done.

### Full panel controls and shared transport

Use **Jump to** to navigate each original front-panel diagram. Click a control to arm Learn, then move or press its hardware counterpart. The active control shows an amber outline while waiting for MIDI. The Model 12 groups its channel strips, recorder buttons and master section. MiniNova places wheels and performance controls on the left, patch controls in the middle, and the filter, Tweak knobs and pads on the right. The KeyLab 49 profile follows the supplied **KeyLab Essential 49** panel and includes the encoders, faders, pads, command center and wheels. Piano keys are omitted from the mapping diagram. Controls marked **Hardware** are operated on the device. For Model 12 analog gain, EQ and compression, compare captures in Effects test.

Connect each controller separately in **Control mapping**, selecting its profile before connecting its port. Both MIDI connections stay active when you change profiles or close Hardware Settings. The Model 12 DAW port and KeyLab DAW port recognize standard Mackie Control transport notes. If a button sends a different message, click its visual transport control and press the physical button to learn it. Button mappings on one port do not replace mappings on the other.

Both devices and the arrangement's **Transport** menu use the same actions. Play / Pause preserves the playhead, Rewind and Fast-forward move in five-second steps, and Record starts a take or finishes the current take. Stop can finish a take started on the other controller. The app supports MCU transport messages and MIDI Learn; device handshakes, hardware LED feedback and functions such as Loop or Punch remain separate.

## Notes rooms and direct capture

Open **Notes → New room**. Add a main recording, video or document and save. Reopen the room to add general items, or select a saved recording, click its timeline, then click **Comment here**. A comment at that position can include text, directly recorded audio or video, and imported attachments. **Go to comment timestamp** returns from a comment to its source recording on the room timeline. WAV items can display a waveform preview. **Open media** uses the Windows media app.

- **Record audio** selects a Windows recording input. **Record ASIO input 1** uses the current Arrangement audio settings and the verified Model 12 capture path.
- **Record video** selects a Windows camera and an optional microphone. Wait until the capture passes its opening state, then click Stop.
- **Record computer output** records the selected Windows playback endpoint using WASAPI loopback. Select the same endpoint the browser or other app plays through. This captures the endpoint mix, including playback routed through the Model 12 when the app uses its Windows playback endpoint. Audio routed exclusively through ASIO and analog signals that never enter Windows playback are outside WASAPI loopback. Route those signals to a recording input to capture them.

The Arrangement **Capture** menu also offers microphone and computer-output capture. An Arrangement capture is limited to 30 seconds and converted to the existing mono timeline format. The multichannel source is saved alongside it. Room recordings allow up to five minutes and preserve the original channels. Room items and their timestamp anchors are copied by shared-folder sync.

## Mixer and Devices workspaces

**Mixer** opens from the arrow rail next to the track headers. The channel panels slide across the timeline. Click the left arrow to return to the same timeline view. The expanded panel shows channel settings, compressor gain reduction, EQ, input, Audio FX, sends, output, groups and automation. Pan adjusts by dragging. Enter a fader level from −120.00 to 0.00 dB or enter `-inf` for silence. Input and output open the shared audio settings. Sends, group routing and automation are pending. **Devices** lets you add, reorder, bypass and remove device instances. Choose Built-in, Model 12, MiniNova or KeyLab / instrument in the catalog. Gain, high-shelf EQ and compression use the existing preview processors. Settings-only items save typed control values for future processing. Applied settings belong to the saved arrangement snapshot and reopen with that snapshot.

On a track with audio, click **Render comparison** to compare dry and processed peaks. **Save processed WAV** saves a mono pre-fader preview. Gain, High-shelf EQ and Compressor also run before the track fader during Arrangement playback. Change a parameter or bypass and click **Apply** to hear it at the next audio block. The input and output meters show pre-fader peaks around the chain. For a MIDI binding, select the track and effect parameter in **Hardware Settings → Control mapping**, then click the diagram control and move the hardware. The binding follows that device instance through reordering. **File → Export WAV** renders the saved arrangement through the same effects and mixer as playback at 48 kHz stereo PCM16. The export covers the arrangement through the last region. MIDI-only sections are silent until instrument playback is available.

## MiniNova Perform Rows

Select **Novation MiniNova** in Control mapping. The six-row matrix displays all labels above the four physical Tweak knobs. Click a row or its position on the right-hand selector to highlight that row and switch the knobs to its mappings. The six rows are Tweak 1–4, FX / Tweak 5–8, Filter, Filter envelope, Amp envelope, and Oscillator. A knob can target different parameters on different rows. Existing single-row mappings appear under Tweak 1–4.

If the physical selector reports distinct MIDI messages, choose a row in the app, set the device to another position, click **Learn selector position**, and move only the selector into the desired position. Repeat for the other rows. When a learned message arrives, the app highlights the matching row. If the selector sends no MIDI or sends the same message for multiple positions, choose the row in the app. This build does not assume the MiniNova sends selector messages.

## Arrangement hub

Click **+** beside Arrangement to choose an Audio or MIDI track. Each track has volume and pan sliders, **Mute**, **Solo**, a Color button that opens the full-spectrum picker, and **×** to remove it. **Edit → Undo** restores a removed track and its clips. Each header and its clips use the chosen color. The lane uses a subtle tint. **File → Import WAV** accepts mono or stereo integer PCM and IEEE float WAV up to 30 seconds. Imported channels are converted to 48 kHz PCM16 for the timeline, and the original file is retained byte-for-byte. Stereo playback and export preserve both channels. **Import MIDI** places a Standard MIDI File at the playhead and keeps its original bytes. MIDI regions support moving, duplicating, reassigning and removing. MIDI playback awaits instrument integration.

Use the Transport strip to play or pause, stop, jump to the start or end, or snap to the nearest bar start within the arrangement. Click the ruler to place the playhead. **Time** shows seconds and **Beats** shows bars and beats in 4/4. Set the project BPM with the tempo button. Both views use the same sample positions. Tempo changes re-label the grid without stretching audio or conforming MIDI to the new tempo. MIDI region duration uses the tempo stored in the file. The experimental arrangement remains bounded to 30 seconds.

## Creative Dock preview

Open **Creative Dock** next to the Arrangement controls. **Detach** moves it into a separate window, and **Reattach** returns it below the timeline. **Project** shows current arrangement clips and device settings in Library. Select or hover an item for details. Pins and clipboard references are kept for the app session. Click a section header or its chevron to expand or collapse that tool. Several sections can stay open together. Scroll inside the dock to reach the remaining controls. The dock remembers your open sections and scroll position during the app session. The Capture and Notes sections open existing tools. **Playground** offers a silent step sketch with its own state. Instrument, comparison, retrospective capture and energy-map panels illustrate future layouts. Open **Help → Find command** or press **Ctrl+Shift+P** to search and run existing menu actions.

### Try a saved EQ on another track

In Creative Dock → Library, select a saved High-shelf EQ and choose a different audio track under **Copy EQ to**. Click **Stage alternative** to open Compare. Press **Play / Pause**, then use **A** for the original mix or **B** for the mix with the copied EQ at the end of the destination chain. This batch supports the two high-shelf EQ types. It copies the saved amount and bypass state. A destination with no audio regions has nothing to process.

**Discard candidate** returns playback to A. **Save as alternative** writes a separate workspace revision without switching your active version. Reopen it from Compare or **File → Open snapshot**. The saved original remains available. Ordinary WAV export uses the active saved version, including while B is playing.
