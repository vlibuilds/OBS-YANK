# OBS YANK credits

**[Vincent Li](https://github.com/vlibuilds)** designed and led development of OBS YANK. His work includes the paired-screen review workflow, station selection and status indicators, time-based replay, VLip transcript search, access history and the capacity model.

OpenAI ChatGPT and Codex assisted with implementation, test automation, documentation and the fictional browser demonstration. The public edition uses generated test patterns and a scripted example. It contains no source recordings.

## Software used by the local console

| Project | Role in YANK |
| --- | --- |
| [OBS Studio](https://obsproject.com/) | Optional publisher. The user selects a scene and starts and stops streaming in OBS Studio. |
| [MediaMTX](https://github.com/bluenviron/mediamtx/releases/tag/v1.22.1) | Local RTMP ingest, HLS delivery and fragmented MP4 recording. The tested version is 1.22.1. |
| [FFmpeg](https://ffmpeg.org/) | Generates synthetic video and silent audio, checks duration and repackages completed segments. The demo uses [x264](https://www.videolan.org/developers/x264.html) for H.264 encoding. See [FFmpeg licensing](https://ffmpeg.org/legal.html) for build-specific terms. |
| [hls.js](https://github.com/video-dev/hls.js) | Optional browser playback for machines without native HLS. The setup guide uses the [1.7.5 light build](https://github.com/video-dev/hls.js/releases/tag/v1.7.5). |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and [Whisper](https://github.com/openai/whisper) | Optional local English transcription. YANK reads timed output from the CLI and indexes the lines for search. |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Voice activity detection using the [whisper.cpp model conversion](https://huggingface.co/ggml-org/whisper-vad). |
| [Python](https://www.python.org/) | Standard library services for the web interface, process management, sessions, archive catalogue and tests. |

## Scope

YANK is an independent project by Vincent Li. The names of upstream projects identify software used with the console. They imply no affiliation or endorsement.

The repository contains the original console source, a standalone simulation, documentation and project artwork. Install third-party software separately using [SETUP.md](SETUP.md). Upstream licenses and notices apply to their respective components. Preserve those notices and check the applicable terms before redistributing any runtime or player.

No general open-source license is granted for the original YANK application, demonstration, documentation or artwork.
