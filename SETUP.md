# Set up OBS YANK 1.1

**[Try the audit demo](https://vlibuilds.github.io/OBS-YANK/)** · [Audit procedure](README.md#review-one-incident) · [Credits](CREDITS.md)

For the fictional Shuttle 42 case, open the demo or double-click `index.html`. It uses scripted transcript lines and needs no installation. The steps below run the actual recorder, viewer and optional speech search on **one computer**.

## 1. Install the local tools

Download and extract the [repository](https://github.com/vlibuilds/OBS-YANK) or clone it. Open a terminal in the folder containing `yank.py`.

| Tool | Purpose |
| --- | --- |
| [Python 3.11+](https://www.python.org/downloads/) | Runs the local console using the standard library. |
| [MediaMTX 1.22.1](https://github.com/bluenviron/mediamtx/releases/tag/v1.22.1) | Receives RTMP streams, records segments and serves the HLS live view. YANK starts its own instance. |
| [FFmpeg](https://ffmpeg.org/download.html) | Creates test signals, packages MP4s and extracts audio for transcription. Use a build with lavfi, testsrc, testsrc2, smptebars, libx264 and AAC. |
| [OBS Studio](https://obsproject.com/) | Sends the scene you choose in step 4. The generated test works without OBS. |

Put the first three tools on PATH. Check `python --version`, `mediamtx --version` and `ffmpeg -version`. Substitute `py -3` on Windows or `python3` on macOS and Linux if needed.

**For live video**, use a browser with native HLS support or install the local player. Under **Assets** on the [hls.js 1.7.5 release](https://github.com/video-dev/hls.js/releases/tag/v1.7.5), download `release.zip`. Extract it and copy `dist/hls.light.min.js` beside `yank.py`. Keep the [license](https://github.com/video-dev/hls.js/blob/v1.7.5/LICENSE) and notices. Saved MP4 playback works independently.

## 2. Verify recording and replay with silent test feeds

Run the following command without opening OBS.

```sh
python yank.py
```

1. Open [the local console](http://127.0.0.1:8920/) if it does not open automatically. Add `--no-open` to suppress the automatic launch.
2. In **Live view**, check the paired patterns on Studio 01, Studio 02 and Edit 01. Edit 02 should be offline. **Left**, **Right** and **Both** change how the live feed is displayed.
3. After roughly 20 seconds, open **Recordings**. Select a station and play a completed segment. Try **Save MP4**. These silent feeds test the media path. They have no searchable speech.
4. Stop this test with **Ctrl+C** in the terminal before switching modes. The demo keeps a rolling archive of roughly eight minutes and removes its temporary files on normal shutdown. Downloads remain.

<a id="vlip"></a>
## 3. Enable VLip search (optional)

Skip this step to review by time alone. YANK uses local speech recognition directly. The separate Windows VLip app is only needed if you want to trim an exported file using that tool.

Create a folder called `VLIP` next to `yank.py`. Place these files inside it, keeping the names shown.

| Local file | Where to get it |
| --- | --- |
| `whisper-cli.exe` on Windows or `whisper-cli` on macOS/Linux | [whisper.cpp](https://github.com/ggml-org/whisper.cpp). Include its required runtime libraries. Use a build with VAD and JSON output. |
| `ggml-small.en-q5_1.bin` | [English Whisper Small model](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-small.en-q5_1.bin) |
| `ggml-silero-v5.1.2.bin` | [Silero voice activity model](https://huggingface.co/ggml-org/whisper-vad/tree/main) for whisper.cpp. Choose version 5.1.2. |

The model files must be the actual binaries. Downloading a model information page or a Git LFS pointer will not work. Keep third-party notices with the tools.

In OBS mode a background worker uses two CPU threads, processing one file at a time. It checks existing recordings on startup, reuses valid transcripts and queues new segments as they close. To turn off transcription and search, create an empty file called `VLIP.off` **beside** `yank.py` and restart. This leaves existing transcripts on disk.

<a id="optional-local-obs-test"></a>
## 4. Send a fictional case from OBS Studio

Each dispatcher workstation sends **one stream** containing both of its monitors and the intended audio. The YANK host receives and saves that stream. If you test a second workstation, give it its own station key and review its recording separately.

Use a separate test profile and scene collection. Keep personal information, credentials, the YANK viewer and the terminal out of the scene. Leave microphones and unrelated audio disabled. Only publish authorized test content.

1. **Start the host.** Run `python yank.py --obs` and type `RECORD` at the prompt. Open [the local viewer](http://127.0.0.1:8920/) and sign in with the temporary viewer code in the terminal.
2. **Prepare the scene.** Arrange two fictional windows or media sources side by side in one OBS scene, or use a prerecorded side-by-side sample. Check that both sides are legible. To test search, include a spoken line such as “Please confirm Gate Seven” in the sample. Check its audio meter and streaming audio track.
3. **Connect one station.** In OBS open **Settings → Stream**, choose **Custom**, then enter the server address printed by YANK (normally `rtmp://127.0.0.1:19370/studio`). Copy the entire station key, including its query string, into **Stream Key**. The viewer code is for the browser only. Both credentials change each run.
4. **Start streaming.** Use H.264 video, AAC audio and a two-second keyframe interval. Select **Start Streaming** in OBS. YANK records the incoming stream. OBS’s own **Start Recording** button saves a separate file and does not send it to YANK.
5. **Verify the archive.** Confirm a feed and recording activity under **Live view**. Let the test run for at least 75 seconds. Segments target one minute and close at a suitable keyframe. Under **Recordings**, play the first finished MP4 and confirm both desktops and the intended audio.
6. **Finish the feed.** Select **Stop Streaming** in OBS and allow the last segment to appear. Keep the YANK terminal open during review.

## 5. Find and audit the incident

- **By time:** Select the station, UTC date and time, then **Find recording**. The clock reflects when the relay received the stream. Convert local call times to UTC using the correct date. With prerecorded material, an on-screen clock may describe a different day. Match a visible or spoken event before comparing timestamps.
- **By speech:** In **Recordings**, clear any unwanted time or station filters. Search for `confirm` after transcription finishes. Matching ignores capitalization and uses text within one transcript line. Select a match to play up to two seconds before the words. Check adjacent files for earlier context.
- **By outcome:** Follow the [incident review procedure](README.md#review-one-incident). Verify the original video and audio. Record the cue, action, result or accepted handoff and any evidence gaps in the [worksheet](https://vlibuilds.github.io/OBS-Audit/worksheet.html).
- **For a clip:** **Save MP4** downloads the entire selected segment. Open it manually in [VLip for Windows](https://github.com/vlibuilds/VLip) to trim a copy. If an incident crosses files, save each needed segment. The public console does not assemble them automatically.

**Read the two clocks together.** If the file starts at 22:13:20 UTC and the selected line says 0:16, the match is at 22:13:36 UTC. Playback starts up to two seconds earlier for context. Selecting a different line updates both the match time and the offset. Cite the original event time once you have checked the recording.

### If you cannot find a match

| What you see | What to do |
| --- | --- |
| No saved file yet | Check the station and live feed. Wait for the segment to close or stop streaming. Check available disk space and any console warning. |
| Queued, Processing or Retrying | Play the MP4 now. Search becomes available when the text is ready. |
| Disabled | Check the three files in `VLIP`, remove `VLIP.off` if appropriate and restart in OBS mode. |
| No audio track | The file contains video only. Check the OBS stream audio track before the next test. |
| No speech detected | Listen to the original. Quiet or unclear speech may have been missed. |
| Failed | Check available space, model files, CLI compatibility and libraries. The video remains available. |
| Ready, but no results | Clear filters and try one distinctive word. Check the preceding and following segments. Misspellings or a split phrase can hide a match. |

**Continue the review.** In [VLip for Windows](https://github.com/vlibuilds/VLip/blob/main/docs/windows.md#review-a-yank-recording), use a known frame to check the clock before trimming. In the [OBS Audit guide](https://github.com/vlibuilds/OBS-Audit/blob/main/GUIDE.md), see how to use the worksheet to cite the source, rate the decision and follow up on evidence gaps.

## 6. Shut down and handle test data

Stop OBS streaming first. Press **Ctrl+C** in the YANK terminal and allow pending transcripts to finish. Closing a tab or signing out leaves the recorder running.

OBS mode keeps files under `.obs-yank` in your user home directory. `Recordings` holds finished MP4s, `Incoming` holds unfinished segments and `Transcripts` holds timed JSON. The archive index and access history are also stored there. Keep all of them private. Remove test data and downloaded copies according to your retention rules after shutdown. There is no automatic cleanup in OBS mode.

The viewer uses loopback port 8920, RTMP uses 19370, and the media API and HLS use temporary loopback ports. Keep all listeners local. The shared viewer code changes each run and sessions expire after eight hours. **Access log** shows requests. **Capacity** estimates bandwidth and storage without changing the relay.

## Tests

Run the fast tests from the source directory.

```sh
python -B -m unittest test_yank -v
```

For the generated media test, install the prerequisites and run one of the following.

**Windows PowerShell**

```powershell
$env:YANK_TEST_MEDIA = "1"
py -3 -B -m unittest test_yank -v
```

**macOS or Linux**

```sh
YANK_TEST_MEDIA=1 python3 -B -m unittest test_yank -v
```

The media test uses generated publishers to check live delivery and a completed MP4. The speech unit tests use controlled responses. To test your actual audio mix, model and OBS profile, repeat steps 3–5. The public demo cannot verify a workstation, network capacity or full-shift performance.
