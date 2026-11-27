# Music Project Windows recording test

Extract the entire **MusicProject-Windows-x64** ZIP and open **MusicProject.exe** from the extracted folder. The build is for private evaluation and is unsigned. It uses your existing Tascam Model 12 Windows driver. Keep all extracted files together.

1. Close Ableton. Connect the Model 12 by USB and set channel 1 to **LIVE** with a signal source plugged in. Set monitor volume low.
2. Click **Scan audio devices** and choose the **ASIO / Model Mixer ASIO** entry in the device list.
3. Click **Record input 1 • 10 s**. Make a recognizable sound on input 1. The app records at 48 kHz with software input monitoring off. The app requests 256 frames and accepts a supported driver buffer.
4. Wait for the clip to appear. The app places the take at frame 0 on the selected track. For playback, route the USB returns to your monitors and set mixer strips 1 and 2 to **PC** if you are listening through those strips. Click **Play** and listen for the recorded sound and any dropouts.
5. After a clean take, stop playback, return channel 1 to **LIVE**, and choose **New session**. Record a disposable take and disconnect USB after a few seconds. Check whether a shorter take appears with an **interrupted** status. Reconnect and scan again to replay it.

If Windows blocks the executable or the device is missing, report the exact message. Include the app revision from BUILD-REVISION.txt and the device name, without sharing audio unless you choose to. Local sessions are stored under `%LOCALAPPDATA%\MusicProject\sessions`. Close the app normally before replacing the extracted program folder.
