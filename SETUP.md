# Run OBS YANK locally

Vincent Li • Local source edition

Open `index.html` for the standalone simulation. The instructions below run the separate media pipeline on one machine. No OBS profile is required for the generated demo.

## VLIP

Optional for OBS mode. Skip this section for the silent test patterns. To try search without installing models, use the fictional examples in `index.html`.

1. Complete the prerequisites below. Create a folder named `VLIP` beside `yank.py`.
2. Put [whisper.cpp](https://github.com/ggml-org/whisper.cpp) CLI and its required runtime libraries there. Name the executable `whisper-cli.exe` on Windows or `whisper-cli` on macOS or Linux. Use a build supporting VAD and JSON output. Add [ggml-small.en-q5_1.bin](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-small.en-q5_1.bin) and the [Silero 5.1.2 model](https://huggingface.co/ggml-org/whisper-vad) named `ggml-silero-v5.1.2.bin`.
3. Follow the local OBS steps below with fictional spoken audio. With these files present, OBS mode processes existing and newly closed MP4s in the local archive. The single worker uses two CPU threads. Allow pending work to finish on shutdown.
4. Open **Recordings**. Play any saved segment, check its VLIP status or enter a phrase to search ready transcripts across stations. Clear the time and station filters for the widest search. Matching ignores capitalization and stays within one transcript line. A result opens the original MP4. Times use the console’s UTC clock.
5. Timed JSON lives in `~/.obs-yank/Transcripts` by default. Protect and delete it along with its recordings. To disable transcription and search, create an empty `VLIP.off` beside `yank.py` before starting. Existing transcript files remain on disk.

## Install the prerequisites

- [Python 3.11 or later](https://www.python.org/downloads/) runs the console with the standard library.
- [MediaMTX 1.22.1](https://github.com/bluenviron/mediamtx/releases/tag/v1.22.1) receives the local test streams and serves HLS.
- [FFmpeg](https://ffmpeg.org/download.html) generates color patterns and packages complete MP4 files. Use a build with the lavfi input, testsrc, testsrc2, smptebars, libx264 and AAC.
- Use a browser with native HLS playback, or install the [hls.js light build](https://www.npmjs.com/package/hls.js/v/1.7.5) locally. For the latter, copy `dist/hls.light.min.js` from that package next to `yank.py` and keep its license and notices. The browser requests only the local copy. The MP4 player works independently of live HLS.

Install the first three tools on your PATH. Check them with `python --version`, `mediamtx --version` and `ffmpeg -version`. Use `py -3` on Windows or `python3` on macOS and Linux if needed. YANK launches its own relay. Leave any separate MediaMTX service stopped for this test.

## Follow a signal from the viewer to the archive

From the source folder run the following command.

```sh
python yank.py
```

1. Open [the local console](http://127.0.0.1:8920/) if it does not open automatically. The optional `--no-open` flag suppresses the browser launch.
2. Select Studio 01, Studio 02 or Edit 01. Allow a few seconds for the player to buffer. Select **Left**, **Right** and **Both**. Each signal contains a different pair of generated test patterns with silent audio. Edit 02 stays offline.
3. Wait about 20 seconds for a completed segment. Open **Recordings** and enter a station, UTC date and time inside it. Play the matching segment. **Save MP4** downloads the whole segment. Timestamps reflect receipt at the relay, so check neighboring segments near a boundary.
4. **Access log** shows recent playback, download and session requests. A request cannot establish who watched, how long they watched or whether the program was intelligible. **Capacity** models transmission and disk use from illustrative inputs. It does not change the relay.
5. Stop the process with **Ctrl+C** in the terminal. Closing the browser or signing out leaves the relay running. The demo keeps an approximately eight-minute rolling window and removes its temporary files on normal shutdown. Downloads remain.

## Optional local OBS test

Use this mode only for an authorized test with a prepared scene. The console cannot activate a screen, microphone or camera. Every feed you explicitly publish to this test relay is saved to disk. Obtain permission from everyone involved before sending any content. Keep the terminal, keys, private screens and personal data out of the scene.

1. Stop the demo. Run `python yank.py --obs` and enter `RECORD` at the prompt to enable local recording. Sign in using the temporary viewer code in your terminal. New publisher keys and a new code are generated each run.
2. In [OBS Studio](https://obsproject.com/), prepare a separate test profile with two color sources side by side. Review the program output and audio. In **Settings → Stream → Custom**, copy the terminal's server address and the entire stream key for one source. Use H.264, AAC and two-second keyframes.
3. Select **Start Streaming** in OBS. Watch the visible OBS streaming indicator and confirm the feed in YANK. Allow roughly a minute for the first segment to finish. **Recording** indicates recent file activity. Verify the completed file by playing it.
4. Select **Stop Streaming** in OBS. Wait for the final segment and verify playback before using **Ctrl+C** in the terminal. Local recording in OBS is independent of YANK.

The OBS test stores its recordings, unfinished segments, index and access history under `.obs-yank` in the current user's home directory. These files persist across restarts. Keep the directory private, monitor available disk space and manually remove test data after stopping the relay. No archive upload or automatic deletion is configured for this mode.

Only one host is supported. The web console uses loopback port 8920 and RTMP uses loopback port 19370. The media API and HLS player use temporary loopback ports. Do not expose these listeners through a proxy or public address. The viewer code is shared for one run and sessions expire after eight hours.

## Tests

Run the three fast checks without any media dependencies.

```sh
python -B -m unittest test_yank -v
```

To include the generated end-to-end media test, install the prerequisites and set `YANK_TEST_MEDIA` to `1` for that command.

```powershell
$env:YANK_TEST_MEDIA = "1"
py -3 -B -m unittest test_yank -v
```

```sh
YANK_TEST_MEDIA=1 python3 -B -m unittest test_yank -v
```

This test checks three synthetic publishers, the offline source, an HLS playlist and a completed MP4 download. It does not require OBS or access any capture device.
