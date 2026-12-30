# OBS YANK

**[Launch the live demo →](https://vlibuilds.github.io/OBS-YANK/)** · No download or sign-in required.

**Built by [Vincent Li](https://github.com/vlibuilds)** · Local video review and recording prototype

**Find the moment when two screens told different stories.**

A coordinator saved Gate 7 at 09:06:10. At 09:09:30, the message sent to passengers still said Gate 4. Reviewing the first screen alone would make the change look complete.

[![At 09:09:30, Studio 01 shows Gate 7 on the operations board and Gate 4 in the public update.](preview.png)](https://vlibuilds.github.io/OBS-YANK/)

[Open the replay lab](https://vlibuilds.github.io/OBS-YANK/) · [Run the media console](SETUP.md) · [Credits and dependencies](CREDITS.md)

## 1.1 preview · Find spoken moments across recordings

In the [interactive demo](https://vlibuilds.github.io/OBS-YANK/), search **gate** to follow one change across three clips. Try **team** to jump between stations. Each result opens a simulated moment on both screens. The demo uses fictional, hand-written examples.

The [local console](SETUP.md#vlip) can transcribe authorized OBS recordings on your computer using whisper.cpp. Play a finished MP4 while VLIP works, even if transcription fails. In **Recordings**, search a word or phrase across ready transcripts, narrow by station or UTC date, and select a line to hear up to two seconds of context before it. A transcript can mishear words or miss speech. Check the recording before drawing conclusions.

This public source edition runs on one computer. It excludes workstation configurations, private recordings, model weights and bundled executables.

## Try the 15-minute case

[Start the interactive case](https://vlibuilds.github.io/OBS-YANK/). Everything in the simulation is fictional. It uses no recording devices, media server or sample video files.

1. Select **Studio 01** and **Go to 09:09:30**. Compare **Left**, **Right** and **Both**. Which screen establishes what passengers received?
2. Enter **09:11:55** and select **Find recording**. The corrected message appears in the next segment, two minutes and 25 seconds after the first alert.
3. Switch to **Studio 02** and look up **09:07:00**. The archive is missing that interval. Record the gap as an unknown. It cannot tell you what the operator did.

## How the local console works

I designed YANK to answer three separate questions during a review. Is a feed arriving? Is the recorder writing to disk? Can a reviewer actually play the saved segment?

| Step | What YANK checks |
| --- | --- |
| Receive | A local MediaMTX relay accepts one publisher per station. The console compares incoming byte counts over time to flag a stalled signal. |
| Record | YANK checks file activity separately. A live feed can appear before a write is visible. |
| Replay | FFmpeg packages closed segments as MP4 files. YANK indexes their station, receipt time, duration and size. A time search opens the matching segment at the requested offset. |
| Review | The viewer can enlarge either half of a paired program, save the full segment and inspect recent access requests. |

The **Capacity** tab estimates bandwidth and storage. For example, four streams at 2 Mbps each for three hours produce about 10.8 GB per day before overhead. Selecting one side of a video changes the view while the full stream continues to arrive.

### Run the source

Install Python 3.11+, MediaMTX and FFmpeg using the [setup guide](SETUP.md). Then run the following command from the project folder.

```sh
python yank.py
```

The default run creates three silent test signals and leaves a fourth source offline. It uses an eight-minute rolling archive and clears temporary files on normal shutdown. The standalone gate-change scenario and the locally generated color patterns serve different purposes. The first teaches review decisions. The second exercises real video transport, recording and playback.

An optional local OBS test requires explicit confirmation in the terminal and **Start Streaming** in OBS Studio. Only use authorized scenes with permission. Closing the viewer leaves the relay running. Test recordings remain on disk until you remove them. See [how to stop and clean up](SETUP.md#optional-local-obs-test).

## What was tested

The [test suite](test_yank.py) passed on macOS with the optional media test enabled. It covered local sessions, station keys, archive lookup, byte-range playback, three generated RTMP publishers, an offline source, an HLS playlist and an MP4 download.

The console runs on one computer. A manual OBS session, Windows playback and multi-host performance remain unverified. The access log tracks requests. It cannot establish who watched or for how long.

## Related projects

- [OBS Audit](https://github.com/vlibuilds/OBS-Audit) walks through how to evaluate paired evidence, document uncertainty and turn a finding into coaching.
- [VLip](https://github.com/vlibuilds/VLip) searches a finished recording by time or phrase and exports a shorter clip with context.

Each project works independently. A reviewer can take a saved MP4 from YANK into VLip manually.

[Vincent Li](https://github.com/vlibuilds) led the project design and development. See [credits](CREDITS.md) for implementation support and third-party components. No general open-source license is granted for the original YANK code or artwork.
