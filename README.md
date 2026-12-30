# OBS YANK 1.1

**1. OBS YANK · Find the recording** → [2. VLip · Clip the incident](https://github.com/vlibuilds/VLip) → [3. OBS Audit · Review the evidence](https://github.com/vlibuilds/OBS-Audit)

**[Try the 15-minute audit demo](https://vlibuilds.github.io/OBS-YANK/)** · [Set up the local console](SETUP.md) · [Open the audit worksheet](https://vlibuilds.github.io/OBS-Audit/worksheet.html)

Built by [Vincent Li](https://github.com/vlibuilds) · Local recording and review prototype for OBS Studio

**Did the dispatcher understand the issue, choose an appropriate action and follow through?** A call can tell you what someone promised. Reviewing both desktops before and after the call shows what triggered it, what changed in the system and whether the next person received the right information.

YANK saves an authorized OBS stream in short, playable recordings. Find a moment by station and time, or search the words spoken across recordings with optional VLip transcription. **You can play a finished recording while transcription is queued, running or unavailable.**

[![In the fictional Studio 01 case, the operations board shows Gate 7 while the first passenger alert still shows Gate 4.](preview.png)](https://vlibuilds.github.io/OBS-YANK/)

## Try an audit in your browser

For OBS Audit, follow one workstation’s recording from the first cue through the outcome. A YANK host can store streams from several workstations. Each stream is a separate recording with its own timeline.

The [replay lab](https://vlibuilds.github.io/OBS-YANK/) uses fictional screens and scripted transcript lines. It needs no sign-in, camera, microphone or OBS installation. Search **gate** and select a result to open both screens at that time.

| Time in the demo (UTC) | What the reviewer can establish |
| --- | --- |
| 09:02:00 | A warning about the Gate 4 closure appears. This is the first visible cue. |
| 09:03:00–09:08:00 | During the call, the operator repeats Gate 7 at 09:04:20 and saves it at 09:06:10. |
| 09:09:30 | The board shows Gate 7, but the first passenger alert still says Gate 4. A review ending with the call would miss this. |
| 09:10:45–09:11:55 | The driver confirms Gate 7. The passenger notice is corrected 2 minutes and 25 seconds after the first alert. Those are separate outcomes. |

Try **team** to switch stations through search results. Then select **Studio 02** and look up **09:07:00**. The recording is missing. Mark that step **Unclear** unless another source establishes what happened.

**Follow the case into the other tools.** In the [VLip demo](https://vlibuilds.github.io/VLip/), select **Find incident** and search for **alert**. The two alerts at 04:00 and 04:15 are elapsed times in a compressed example. Return to [OBS Audit](https://vlibuilds.github.io/OBS-Audit/) to assess the first alert at 09:09:30 and the correction at 09:11:55 on the full timeline.

## How OBS, YANK and VLip work together

| Tool | What it does | What the reviewer does |
| --- | --- | --- |
| **OBS Studio** | Combines both monitors of one dispatcher workstation and the selected audio into a single stream. | Check that both screens are readable and the audio meter responds, then select **Start Streaming**. |
| **OBS YANK** | Receives the stream locally and saves each completed segment as an MP4. | Check **Live view**, then play a saved file under **Recordings** to verify the archive. |
| **VLip search in YANK** | An optional local whisper.cpp worker creates timestamped text beside the archive. The video stays in place. | Search a word or phrase across ready transcripts. Select a match to start up to two seconds before the line. Check the original audio and screens. |
| **[VLip for Windows](https://github.com/vlibuilds/VLip)** | Optionally trims a saved video into a separate review clip. | Choose **Save MP4** in YANK, then open the downloaded file in VLip manually. YANK saves one whole segment per download. Keep adjacent files if the incident crosses a boundary. |
| **[OBS Audit](https://vlibuilds.github.io/OBS-Audit/)** | Provides a practice case and a [blank worksheet](https://vlibuilds.github.io/OBS-Audit/worksheet.html). | Record your findings and timestamps. The reviewer decides what the evidence supports. |

**Already have an OBS recording?** Open the full MP4 directly in VLip. It is the simplest way to make one continuous clip when the incident spans several YANK files. If the saved segment already shows the complete incident, you can review it in YANK and go straight to the worksheet.

YANK searches its archive without the desktop app. When you open a downloaded MP4 in VLip, it can generate its own transcript. The line times can differ. Carry over the station, file start and verified event time manually. The projects do not automatically share media, transcripts or ratings.

## Review one incident

1. **Find an anchor.** Use a known call time or search for a distinctive phrase. YANK shows the relay’s UTC time. Convert a local call time using the date and time zone, then confirm the match against the recording.
2. **Trace the decision.** Start three minutes before the full call and review another five to eight minutes afterward. Extend the window if the first cue or outcome falls outside it. With no call, use the first visible alert or message. Check earlier and later files as needed.
3. **Check ownership.** What showed the dispatcher recognized the issue? What did they verify before acting? Look for the saved result or an acknowledgment from the next owner. A sent message alone leaves acceptance open.
4. **Document the finding.** Cite the station, file and timestamp. Use **Met** or **Missed** for supported conclusions, **Unclear** for missing evidence and **N/A** only when the step did not apply. Record one strength and one coaching point.

For Shuttle 42, the operator saved the correct gate. The first alert still directed passengers to the wrong gate. A useful coaching point is to compare the outgoing notice with the saved board before sending. The correction is visible at 09:11:55. Whether every passenger saw it remains unclear.

## Run the local prototype

Follow [SETUP.md](SETUP.md) for prerequisites, OBS settings, model files and verification.

| Start here | Expected behavior |
| --- | --- |
| [Browser demo](https://vlibuilds.github.io/OBS-YANK/) | Scripted case with searchable examples. No actual recording or transcription. |
| `python yank.py` | Three silent test feeds and one offline station. Temporary eight-minute rolling archive. |
| `python yank.py --obs` | One-computer test with an explicitly published OBS stream, persistent recordings and optional [VLip search](SETUP.md#vlip). |

Check three things separately. Is the stream arriving? Is the recorder writing to disk? Can you play the saved segment? **Live view** shows feed and recording activity. **Recordings** lets you verify playback. **Capacity** estimates bandwidth and storage. Four streams at 2 Mbps each for three hours use about 10.8 GB before overhead.

The public console runs on one computer. Use fictional material and keep the viewer and relay on loopback. The repository excludes live workplace data, private network settings, model weights and third-party executables. The access log records requests. It cannot establish who watched or for how long.

## What has been tested

All seven [tests](test_yank.py) passed on macOS with the media test enabled. In a separate two-stream test, four completed recordings were available during transcription. Searching for `return` found 12 lines across the four files, and the same results were available after reloading the archive. The publishers used generated test footage and FFmpeg. A manual OBS session on Windows, remote access and a full shift remain unverified.

See [test instructions and limitations](SETUP.md#tests) and [credits and licensing](CREDITS.md). No general open-source license is granted for the original YANK code or artwork.
