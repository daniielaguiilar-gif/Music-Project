# Music Project Windows recording test

Extract the entire **MusicProject-Windows-x64** ZIP and open **MusicProject.exe** from the extracted folder. The build is for private evaluation and is unsigned. It uses your existing Tascam Model 12 Windows driver. Keep all extracted files together.

1. Close Ableton. Connect the Model 12 by USB and set channel 1 to **LIVE** with a signal source plugged in. Set monitor volume low.
2. Open **Audio Settings**, click **Scan devices**, and choose **ASIO / Model Mixer ASIO**. The app shows the detected sample rate and preferred buffer, including which rates and buffer sizes it can use. Keep the detected rate and **Driver default**, or choose other supported settings, then click **Apply**.
3. Click **Record input 1**. Wait until the window says **Recording input 1**, make a recognizable sound, then click **Stop recording**. Arrangement takes can run for up to 30 seconds. The app records at 44.1 or 48 kHz using your selected audio settings, with software input monitoring off.
4. Wait for the clip to appear. The app places the take at frame 0 on the selected track. For playback, route the USB returns to your monitors and set mixer strips 1 and 2 to **PC** if you are listening through those strips. Click **Play** and listen for the recorded sound and any dropouts.
5. After a clean take, stop playback, return channel 1 to **LIVE**, and choose **New session**. Record a disposable take and disconnect USB after a few seconds. Check whether a shorter take appears with an **interrupted** status. Reconnect, scan again in Audio Settings, and apply the device to replay it.

If Windows blocks the executable or the device is missing, report the exact message. Include the app revision from BUILD-REVISION.txt and the device name, without sharing audio unless you choose to. Local sessions are stored under `%LOCALAPPDATA%\MusicProject\sessions`. Close the app normally before replacing the extracted program folder.


## Audio diagnostics

Open **Diagnostics** and run the input test to log the selected and negotiated settings, samples per callback, total capture frames, and build revision. You can select a previous result, copy it, or repeat its settings. Reports live in the local sessions directory and contain text only. Test audio uses the existing local recording store and is not placed on the arrangement by this command.

Original takes preserve the device sample rate. The arrangement clock remains at 48 kHz, and the prototype converts audio as needed for placement and playback. Conversion uses linear interpolation for this test build.
