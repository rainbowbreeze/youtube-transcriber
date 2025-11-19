# Project Overview

This project is a Python command-line application for transcribing YouTube videos. It downloads the audio from a YouTube video in MP3 format, converts it to WAV, and then uses the `pywhispercpp` library to transcribe the audio to text.

The main script is `transcript_youtube.py`. It uses the following libraries:
- `yt-dlp` to download the audio from YouTube.
- `pydub` to convert audio files.
- `pywhispercpp` to perform the audio transcription.

# Building and Running

## Setup

1.  **Create and activate a virtual environment:**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Running the application

To transcribe a YouTube video, run the following command:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL>
```

You can also specify the model size to use for transcription:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --model <MODEL_SIZE>
```

To set the logging level:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --log-level <LOG_LEVEL>
```

To specify a directory for audio files:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --audio-dir <AUDIO_DIRECTORY>
```

To save the transcription to a file:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --tofile <OUTPUT_FILENAME>
```

To suppress logging output:

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --nologs
```

Available model sizes are: `tiny`, `base`, `small`, `medium`, `large-v1`, `large-v2`, `large-v3`.

Note: The downloaded audio file will be named after the video title.

# Development Conventions

- The application uses the `logging` module for logging.
- The whisper models are downloaded to the `whisper_models` directory.
- Temporary WAV files are created during processing and are automatically cleaned up.
- The project follows a functional programming paradigm where appropriate.
- All code should be compatible with Python 3.11.
- The `README.md` file should be kept in sync with any changes to the codebase.
- The `GEMINI.md` file should be kept in sync with any changes to the codebase.
- The project uses a `.gitignore` file to exclude virtual environments, and other non-essential files from version control.
- Ensure all new functions and classes have comments.
- DO NOT over engineer things. Start with the simplest implementation.
- Always keep the performance and security as a first priority.
- Ask for any clarification rather just guessing things if you are not clear about anything.

