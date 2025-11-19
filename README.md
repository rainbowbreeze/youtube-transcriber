# youtube_transcriber
Transcribe a YouTube video by downloading its audio in MP3 format, converting it to WAV, and then transcribing the audio.

## Requirements
- Python 3.11 or 3.12 (as of April 2025, does not work with Python 3.13)
- Virtual environment (recommended)

## Setup
```bash
# Create and activate virtual environment
python3.11 -m venv .venv
source .venv/bin/activate  # On Unix/macOS
# or
.venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```


## Usage

### Transcribing a YouTube video
The YouTube video download is done using [yt-dlp](https://github.com/yt-dlp/yt-dlp). The audio file transcription is done using [pywhispercpp](https://github.com/abdeladim-s/pywhispercpp), and should be able to leverage GPU on different systems.

```bash
python transcript_youtube.py --yt <YOUTUBE_VIDEO_URL> --model medium --log-level INFO
```

Language of the video is automatically detected, so it works with all the languages supported by whisper.  
It could be possible to force the automatic translation and transcription to a particular language, but the Model class needs to be configured in code.


### Command Line Parameters

#### Mandatory Parameters
- `--yt`: URL of the YouTube video to transcribe
  ```bash
  --yt https://www.youtube.com/watch?v=dQw4w9WgXcQ
  ```

#### Optional Parameters
- `--model`: Whisper model size to use (default: "medium")
  ```bash
  --model medium  # Options: tiny, base, small, medium, large-v1, large-v2, large-v3
  ```
  Available model sizes:
  - tiny: Fastest but least accurate
  - base: Good balance of speed and accuracy
  - small: Better accuracy, slower
  - medium: Even better accuracy, slower
  - large: Best accuracy, slowest
More on available models at https://absadiki.github.io/pywhispercpp/#pywhispercpp.constants.AVAILABLE_MODELS .

- `--audio-dir`: Directory to save the downloaded audio file. If not specified, a temporary directory is used.
  ```bash
  --audio-dir ./audio_files
  ```
  The downloaded audio file will be named after the video title.

- `--tofile`: Save transcription to a file. If a filename is provided, it will be used. Otherwise, the filename will be the video title with a `.txt` extension.
  ```bash
  --tofile my_transcription.txt
  ```

- `--nologs`: Suppress all logging output, showing only the final transcription.
  ```bash
  --nologs
  ```

- `--log-level`: Set the logging level (default: "INFO")
  ```bash
  --log-level INFO  # Options: DEBUG, INFO, WARNING, ERROR, CRITICAL
  ```
  Available log levels:
  - DEBUG: Detailed information for debugging
  - INFO: General information about program execution
  - WARNING: Warning messages for potential issues
  - ERROR: Error messages for serious problems
  - CRITICAL: Critical errors that may prevent program execution



## Notes

- Time required to transcribe a file of 2558 seconds, in Italian, using only the CPU of a Mac M1 Pro
  - base: 202 secs
  - small: 555 secs
  - medium: 1503 secs
- Time required to transcribe a file of 2558 seconds, in Italian, using the GPU of a Mac M1 Pro
  - medium: 264 secs
- Quality of the models:
  - The quality bump in the translation between base and small model is noticable, with small model way better than base model (more words translated, better puntuation, etc).
  - The quality bump in the translation between small and medium, altough noticable, doesn't impact significantly the final quality of the translation. However, medium model captured a few specific words, while small model didn't, some more abbreviations and brand names, but the message is understandable.
  - So, **my reccommendation** is to use small model if CPU is the only available option: it does its job with minor issues. Otherwise, if a GPU is available, or a good quality of the transcription is needed, or time is not an issue, use the medium model.
- Temporary WAV files are created during processing in a temporary directory, and automatically cleaned up if the transcription was successful
- whisper models are downloaded under the `whisper_models` project folder, instead of user folder.
  - change it in the code if you prefer to use shared models across different apps using whispercpp module.



## Acknowledgements

This project utilizes the following amazing open-source libraries:

*   [yt-dlp](https://github.com/yt-dlp/yt-dlp): For downloading audio from YouTube videos.
*   [pydub](https://github.com/jiaaro/pydub): For audio file format conversion.
*   [pywhispercpp](https://github.com/abdeladim-s/pywhispercpp): For efficient and accurate audio transcription using Whisper models.



## License

Project released under [GNU GPL 3](LICENSE).
