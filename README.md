# Vitaud Transcrib

**Turn recordings and YouTube videos into clean, structured text, on your own Mac.**

Vitaud Transcrib is a native macOS app that combines [whisper.cpp](https://github.com/ggml-org/whisper.cpp) speech recognition with a language model of your choice. Drop in an audio file or a YouTube link and get a plain transcript, subtitles, or a Markdown document with headings, a table of contents and a glossary.

Transcription always runs locally. The language model can run locally too, through [LM Studio](https://lmstudio.ai), or you can choose Claude in the cloud.

## Why another transcription tool?

Language models make transcripts readable, but they also quietly drop sentences, swap names and "improve" what was said. Vitaud Transcrib **checks the model's work**: it compares every formatted section with the original transcript, word by word.

- Small wording changes are listed, so you can review them.
- If a longer passage was lost, invented or replaced, the answer is rejected and the model gets one more try.
- If that fails too, the section keeps its original wording and is flagged.

You get the readability of an AI-edited document and can still see where the wording changed.

## Features

- **Audio, video and YouTube:** OPUS, MP3, MP4, WAV, M4A, AAC, FLAC and OGG files, plus YouTube links by drag and drop or ⌘V
- **Four output formats:** TXT, SRT, VTT and Markdown
- **Nine languages:** German, English, French, Spanish, Italian, Dutch, Portuguese, Japanese and Chinese, plus automatic detection
- **Names and topics:** give Whisper and the language model the correct spelling of names and technical terms
- **Your choice of model:** any language model in LM Studio, or Claude with an estimated cost for each run
- **No repeated work:** try another language model on a YouTube video without downloading or transcribing it again
- **Batch processing:** a queue with a traffic-light status for each file, and a live log of every command
- **Safe by default:** existing files are never overwritten, and the Claude API key is stored in the macOS keychain

## How it works

```text
Audio file ───────────────┐
                          ├─► ffmpeg ─► whisper.cpp ─► TXT / SRT / VTT
YouTube link ─► yt-dlp ───┘                  │
                                             └─► LM Studio or Claude ─► word check ─► Markdown
```

## Installation

You need a Mac with [Homebrew](https://brew.sh) and Python 3 with Tk support. The app is developed with Python 3.11.

**1. Install the command-line tools**

```sh
brew install whisper-cpp ffmpeg yt-dlp
```

`yt-dlp` is only needed for YouTube links.

**2. Download a Whisper model**

```sh
mkdir -p ~/whisper-models
curl -L -o ~/whisper-models/ggml-large-v3-turbo.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

**3. Get the app**

```sh
git clone https://github.com/jomaar/vitaud-transcrib.git
cd vitaud-transcrib
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**4. Start it**

```sh
.venv/bin/python desktop_app.py
```

### Optional: a language model for Markdown

- **Local:** install [LM Studio](https://lmstudio.ai), download a model and make sure the `lms` command is available.
- **Cloud:** choose a Claude model in the app and enter your Anthropic API key when asked. API usage is billed by Anthropic.

### Optional: build a double-clickable app

```sh
.venv/bin/pip install pyinstaller
./build_app.sh
```

The finished app is `dist/Vitaud Transcrib.app`. The command-line tools and the Whisper model still need to be installed on the Mac.

## Usage

1. Drop files or YouTube links into the window.
2. Click **Transkription starten** and choose the language, output format and, for Markdown, the language model.
3. Click **Befehle ausführen** and follow the progress in the log.
4. Double-click a file in the list to see its warnings.

Results are saved next to the original file, or in `Downloads` for YouTube videos. The app's interface is currently in German.

The word check also works on its own from the command line:

```sh
python3 transcript_comparer.py transcript.txt document.md
```

## Privacy

| Step | Where it happens |
| --- | --- |
| Speech recognition | On your Mac |
| Markdown with LM Studio | On your Mac |
| Markdown with Claude | The transcript text is sent to the Anthropic API |
| YouTube links | The audio is downloaded from YouTube |

Please only download and transcribe content you have the right to use.

## About the developer

I'm **Jörg Arnold**, and I build practical software tools with AI at their core. This project shows how I like to work: local-first where privacy matters, a free choice of models, and checks that make AI output verifiable instead of asking people to trust it blindly.

More of my tools:

- [nuggets](https://github.com/jomaar/nuggets): a personal knowledge app for close reading, with semantic markup, a concept graph and AI-derived insights
- [marking](https://github.com/jomaar/marking): a single-user annotation editor for plain Markdown files

**Do you have a workflow that AI could make easier, or an idea for a tool?** Find me on [GitHub](https://github.com/jomaar) or [open an issue](https://github.com/jomaar/vitaud-transcrib/issues). Feedback and ideas for this project are welcome too.

## Built with

[whisper.cpp](https://github.com/ggml-org/whisper.cpp) · [FFmpeg](https://ffmpeg.org) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [LM Studio](https://lmstudio.ai) · [Claude](https://www.anthropic.com/claude) · Python and Tkinter

## License

Released under the [MIT License](LICENSE).
