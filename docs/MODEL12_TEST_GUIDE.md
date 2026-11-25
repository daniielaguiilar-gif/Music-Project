# Model 12 — first physical device check

This is a private experimental diagnostic, not the DAW, installer or driver update. The first task is read-only device discovery. Keep your existing manufacturer driver, firmware, and other DAW settings intact; nothing is installed or changed automatically. Do not distribute this package externally.

## Before testing

Close DAWs using the interface, connect Model 12 by USB, and confirm the existing manufacturer driver (Windows) or Core Audio (Mac) works with your normal DAW. Record OS/build, Tascam firmware, Windows driver version if applicable, and the mixer USB audio mode. Do not change firmware or drivers solely for this experiment. Do not disable system security or bypass executable warnings. Unsigned developer binaries may be blocked; if so, report the warning and stop.

## Read-only discovery

1. Download the matching archive from the successful native-diagnostic GitHub Actions run in your private repository. Extract it completely. Check manifest.json for the commit and SHA-256 file hashes. This is an experimental private build; no public release, licence election or code-signing certification.
2. Windows: open a terminal in the extracted folder and run `./music_device_diagnostic.exe list`. macOS: open Terminal in the folder and run `./music_device_diagnostic list` (if the extracted file lacks its execute bit, `chmod u+x music_device_diagnostic` restores that permission; this is not a Gatekeeper bypass).
3. Copy the output for review. Only share device information you intend to share. No audio recording or tone is requested by this command.
4. If the named Model 12 is listed, inspect its actual API and exact input/output names using the CLI help. Use the exact names reported by list. No automatic default-device selection.

Stop at this stage and record any errors, including missing API, missing device, architecture mismatch, runtime library missing or security warning. This is enough to verify the first hardware gate without changing audio routes.

## Later controlled tests (not yet executed)

Once names, mixer routing and advertised rates/buffers are confirmed, choose a supported stable setting, start with single-channel output-only at low physical monitor volume and input-only with a deliberate source. Keep direct and software monitoring distinct; no live input-output loop. Avoid main mix feedback. Then test simultaneous capture/playback and individual channel mapping. Use explicit confirmation; never select a channel from an example alone. Physical round-trip measurement requires a suitable line-level connection (never amplified speaker output). No cable loopback required for first discovery. Test playback/recording in your normal DAW as comparison. Record actual sample rate, buffer, driver-reported latency, input peak/RMS, expected and received frames, xrun availability, any audible issue and repeatability. The initial probe discards recorded samples on exit and does not yet measure physical loopback latency or save WAVs.

## Licence and provenance

Pinned JUCE 8 source: https://github.com/juce-framework/JUCE/tree/dabd5ad13cd869cba41046947fffc8e5ce5cd662 ; exact licence: https://github.com/juce-framework/JUCE/blob/dabd5ad13cd869cba41046947fffc8e5ce5cd662/LICENSE.md . JUCE 8 EULA: https://juce.com/legal/juce-8-licence/ . JUCE 8 Starter may fit an individual whose relevant framework-related annual revenue/funding is within $20,000; terms and seat eligibility must be reviewed by owner. JUCE modules are alternatively AGPLv3. Do not elect a repository licence, publish source or distribute externally without owner decision. Steinberg's ASIO SDK is dual licensed GPLv3/proprietary; see https://www.steinberg.net/developers/ and https://forums.steinberg.net/t/asio-sdk-proprietary-licensing-faq/1044024 . Proprietary agreement is royalty-free and individuals may sign; complete applicable agreement before external proprietary distribution. Internal evaluation in existing private repository is the intended use, not licensing clearance for redistribution. No SDK itself or driver bundled, no paid subscription, legal acceptance or public release arranged. Check exact dependency notices and applicable terms before use; if in doubt, ask vendors. ASIO is a registered trademark of Steinberg Media Technologies GmbH.

## Report template

OS / architecture:
Tascam driver / firmware / USB mode:
List result:
Inspect result:
Unexpected errors:
Later test: actual rate / buffer / selected channels / frame count / xruns (or unavailable) / audible result:
