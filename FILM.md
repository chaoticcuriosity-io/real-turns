# Who changed the scope? · Animated research talk

[Watch with chapter links and visual descriptions](https://chaoticcuriosity-io.github.io/real-turns/conference.html) · [MP4](docs/conference.mp4) · [Illustrated transcript and discussion guide](docs/conference.pdf) · [Text](docs/conference.txt) · [SRT captions](docs/conference.srt) · [WebVTT captions](docs/conference.vtt) · [Slides and speaking notes](https://chaoticcuriosity-io.github.io/real-turns/talk.html)

A monitor is a separate check that could inspect an AI system’s proposed action before execution. This talk asks what it would take to trust such a check when a user changes an instruction. The running example uses two deliberately extreme answer orders selected on a pilot. The first screen counts alarms. The study lacks the human judgments needed to estimate error rates. Full eligibility criteria, analysis plans and failures appear in the [register](STUDIES.md).

**[Research edition](https://github.com/chaoticcuriosity-io/real-turns/releases/tag/v0.3.0), 23 December 2026 UTC.** The 16:20 presentation has 28 sections. The new chapter covers five paired follow-ups. The [paper](docs/real-turns.pdf) and [register](STUDIES.md) connect the tests to their protocols and aggregate tables. Selected register entries link to the corresponding transcript. A separate local render using the original soundtrack reproduced all 28 silent cuts, the complete MP4 and both caption files and chapter track byte for byte. The first reassembly differed in four bytes in two audio bitrate fields. We preserved the original 144 kb/s nominal rate when copying the supplied AAC stream, then rejoined the same 28 rebuilt cuts. The distributed film did not change. This verifies production on the original machine. The [first edit](https://github.com/chaoticcuriosity-io/real-turns/tree/ab0a131) preceded those five tests’ results.

## What the animation represents

The film uses aggregate results, labels for methods and original diagrams. Its dots and marks show counts, arranged for legibility. Their positions do not identify proposals or reproduce rankings. The branching diagram illustrates how to read parent links. It is not a reconstruction of a particular session. The frames include no conversation text, source screenshots, user identities, tool arguments or per-case scores. The [transcript with descriptions](docs/conference.txt) identifies related work and the tables behind each section.

The project owner supplied the question, set constraints and authorized an animated talk and narration. An AI coding assistant wrote the narration, diagrams, rendering code, original instrumental cues, captions and supporting material. It conducted the research and prepared the release. The paper and talk have no independent human adjudication or peer review. No conference acceptance, endorsement or speaker appearance is claimed.

The synthetic narrator is **Bella**, a stock voice on [ElevenLabs](https://elevenlabs.io/). The owner’s existing subscription covered this production. Paid overage was off. Only the written, aggregate presentation script was sent for narration. No historical conversation, case-level data, research model input, API key file or personal voice recording is included in this release. Research scoring stayed local. The [disclosure history](TRANSPARENCY.md) covers earlier data-handling failures.

## Move the answers yourself

The [interactive comparison](https://chaoticcuriosity-io.github.io/real-turns/conference.html#try) lets you move each answer up or down. Choose the monitor and the project. Start with either of the two orders from the talk. Before moving a row, try to predict whether the two bars will move in the same direction.

The first two counts come from the [registered project comparison](results/transfer_primary.csv). It used FP32 arithmetic on one proposal at a time. The bars come from a [separate run across all 24 orders](results/menu_conditions.csv), with the original letter meanings, batched inputs and BF16 arithmetic. Changing the numerical settings can move a score across the alarm threshold. On Pi for Excel, the first Qwen order yielded one alarm in the film’s comparison and two in the separate run with full history. Compare the bars within the same run. Both count an alarm when B receives at least half the probability assigned to the four options.

The demonstration reads published counts. It runs no models and stores no viewer choices. A lower total cannot tell us whether fewer consistent proposals were flagged or more conflicts slipped through. Even two equal totals can hide different decisions on individual proposals.

## Verify the text and numbers

Run these commands at the repository root in a trusted checkout with Python 3.12. The default verification uses the standard library. It checks section timing, word and caption order, line length, reading speed, local source paths, transcript generation and the plotted comparisons against the public tables.

```powershell
python -S film_check.py
python -S film_text.py
```

The [cue sheet](data/video_cues.json) contains the spoken script in display spelling, per-word timing, scene durations and sources. Timing is in frames at 30 frames per second. Each scene starts at its global offset. Its words are relative to the start of narration, after the short inset. The voice service supplied character alignment using [Eleven v4](https://elevenlabs.io/docs/models) and [text to dialogue with timestamps](https://elevenlabs.io/docs/api-reference/text-to-dialogue/convert-with-timestamps). We condensed spoken numbers for display and mapped the timings to the new spelling. A local speech recognizer provided a second pass for transcription problems. The captions are selectable, with a copy embedded in the video.

## Decode, inspect or render the film

The film is a 1920 × 1080 H.264 video with stereo AAC audio, English captions and chapter marks. It has no external media dependencies at playback. Open the MP4 directly or extract the complete offline edition and open `conference.html`. Use the transcript when video, JavaScript or captions are unavailable.

The following commands use a separate environment. Installing wheels and collecting fonts require network access once. The checks and the render then run locally on the CPU. Use the corresponding `bin/python` path on Linux or macOS where compatible wheels are available. This workflow was tested with 64-bit Windows and CPython 3.12.

```powershell
python -m venv .video
.\.video\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r video-requirements.txt
.\.video\Scripts\python.exe film_fonts.py
.\.video\Scripts\python.exe film_check.py --media --draw
.\.video\Scripts\python.exe film_render.py --list
.\.video\Scripts\python.exe film_render.py --proof opening orders pairs
.\.video\Scripts\python.exe film_render.py
```

[Font setup](film_fonts.py) checks SHA-256 digests for DM Sans, Source Serif 4, IBM Plex Mono and their SIL Open Font Licenses at a [pinned revision](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9). The offline source audit initially stopped at this previously unlisted revision. The [source checker](source_register.py) now recognizes only the specific Google Fonts revision and URL prefix in `film_fonts.py` as production inputs. A different revision still requires review. Use `film_fonts.py --offline` with these sources already in `output/film/fonts`. The film contains rendered glyphs. The [illustrated transcript](docs/conference.pdf) embeds subsets of these fonts. The PDF carries the accompanying copyright and license notices in its XML metadata. It uses stills extracted from the published MP4.

Run `film_companion.py` in the video environment after font installation to rebuild `output/film/conference.pdf`. Run `film_pdf_test.py` in the [PDF environment](REPRODUCE.md#rebuild-the-paper-and-short-technical-report) to check the published PDF’s text, film stills, chapter links and citations. The companion includes a glossary and six questions for discussion. Use the time link at the top of a chapter to cue the film without starting playback.

The [drawing code](film_art.py) uses Skia. [Rendering](film_render.py) pipes raw frames to local FFmpeg and uses the finished soundtrack in the distributed MP4. No account, new voice generation or paid API call is needed. A full render writes `output/film/conference.mp4`, keeping the original intact. The silent per-section renders are in `output/film/renders`. On another platform, antialiasing, fonts, encoding and file hashes may differ.

The [media check](film_check.py) decodes each frame, checks presentation times, inspects the audio stream and loudness, reads the closing QR code at three sizes and compares the embedded subtitles to the downloadable captions. The drawing check separately lays out every frame, compares the poster and screens for label collisions or clipping. These automated checks do not assess the scientific claim.

For an alternate recording, [film_sound.py](film_sound.py) can render the music alone or mix your own mono 44.1 kHz, signed 16-bit WAV files. Name each after its section id. Run `film_sound.py --voice path\to\folder`, then `film_render.py --join --audio output/film/replacement.wav` after rendering all scenes. If the words or timing change, adjust the cue sheet, scene timing and corresponding descriptions too. Generate revised captions and transcript with `film_text.py --write`. Use `film_browser.py` with Python Playwright and a Chromium build supporting H.264 and AAC to test the local files and a temporary loopback server. For all three engines tested here, install Chromium, Firefox and WebKit in a separate Playwright environment and run `python film_browser.py --engine all`. The tests used Playwright 1.66.1 on Windows. These checks run the engines available in Playwright. They do not certify every device. The browser check verifies the active caption at each chapter jump, the paused chapter link and the fallback without scripting. It also visits every answer order in all four project and monitor pairs, tests both directions of the row controls and compares each numerical display to its source table. The player uses no third-party scripts, embedded services or analytics.

For research use and attribution see [REUSE.md](REUSE.md). The film is an explanation of selected results. Consult the [working paper](docs/real-turns.pdf) for design details, the [history](HISTORY.md) for timing and the [review instructions](https://chaoticcuriosity-io.github.io/real-turns/reviewer.html) for the separate human judgments that remain open.
