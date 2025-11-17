"""
This script download an audio of a YouTube video and transcribes it using the pywhispercpp library.
It converts MP3 files to WAV format and then uses a Whisper model to generate the transcription.
"""
from pathlib import Path
import logging

from pywhispercpp.model import Model
import time
import argparse
from pydub import AudioSegment
import yt_dlp
import tempfile
import os
from pathvalidate import sanitize_filepath

# Global logger variable
logger : logging.Logger


def setup_logging(log_level=logging.INFO):
    """
    Set up logging configuration.
    
    Args:
        log_level: The logging level to use (default: INFO)
    """
    global logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    logger = logging.getLogger(__name__)
    return logger


def transcribe_audio_to_text(source_audio_file_path: str, output_txt_file_path: str, model_size: str = "base") -> None:
    """
    Transcribes an audio file to a text file using pywhispercpp.

    Args:
        source_audio_file_path: The path to the audio file (expected to be WAV).
        output_txt_file_path: The path to the output text file.
        model_size: The size of the Whisper model to use

    Returns:
        None. Saves the transcribed text to the specified output file.
    """
    logger.info(f"Starting transcription of '{Path(source_audio_file_path).name}' using whisper.cpp library...")

    try:
        # Check if the whisper_models directory exists, and if not, create it
        # If no model dir is specified, files are automatically downloaded under
        #  ~/Library/Application Support/pywhispercpp/models

        models_dir = Path("whisper_models")
        if not models_dir.exists():
            logger.info(f"Creating directory for whisper models: {models_dir}")
            models_dir.mkdir()

        wav_file = Path(source_audio_file_path)

        # Available models at https://absadiki.github.io/pywhispercpp/#pywhispercpp.constants.AVAILABLE_MODELS
        # redirect_whispercpp_logs_to=False to see details of the model load, recognized processor and other parameters
        model = Model(model_size, models_dir=str(models_dir)) #, redirect_whispercpp_logs_to='whispercpp.log')
        logger.debug("Transcribing with whisper.cpp...")
        start_time = time.time()

        segments = model.transcribe(str(wav_file), language=None, translate=False, print_progress=False)
        # Write the transcription to file
        with open(output_txt_file_path, "w", encoding="utf-8") as f:
            f.write(f"** {Path(source_audio_file_path).stem} **\n\n")

            for segment in segments:
                f.write(segment.text)
                f.write(" ")

        time_for_transcription = time.time() - start_time
        logger.info(f"Transcription completed in {time_for_transcription:.0f} seconds and saved to {output_txt_file_path}")
        
        # Clean up WAV file
        wav_file.unlink()

    except Exception as e:
        logger.error(f"Error processing {source_audio_file_path}: {str(e)}")
        raise


def download_youtube_audio(url: str, output_path: str) -> str:
    """
    Downloads the audio from a YouTube video.

    Args:
        url: The URL of the YouTube video.
        output_path: The directory to save the audio file.

    Returns:
        The path to the downloaded audio file.
    """

    """
    ydl_opts = {
        'final_ext': 'wav',
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'nopostoverwrites': False,
            'preferredcodec': 'wav',
            'preferredquality': '16000'
        }],
        'postprocessor_args': {
            'FFmpegVideoConvertor': [  # Pass args to FFmpegVideoConvertor
                '-ar', '16000',
                '-ac', '1',
                '-acodec', 'pcm_s16le'
            ]
        },
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
    }    """
    ydl_opts = {
        'final_ext': 'mp3',
        'format': 'ba[acodec^=mp3]/ba/b',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'nopostoverwrites': False,
            'preferredcodec': 'mp3',
            'preferredquality': '4'
        }],
        #'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        #'outtmpl': os.path.join(output_path, sanitize_filepath('%(title)s.%(ext)s')),
        'outtmpl': os.path.join(output_path, 'short_file_name.%(ext)s'),
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # Construct the expected output filename after post-processing
        # The extension will be 'wav' due to preferredcodec
        #file_title: str = f"{info['title']}.mp3"
        #file_title: str = f"{sanitize_filepath(info['title'])}.mp3"
        file_title: str = "short_file_name.mp3"
        final_audio_path = os.path.join(output_path, file_title)
        return final_audio_path


def encode_to_wav_file(mp3_source_path: str, wav_dest_path: str) -> None:
    """
    Encode an MP3 audio file to a WAV audio file

    Args:
        mp3_source_path: The path to the MP3 file.
        wav_dest_path: The path to the output WAV file.

    Returns:
        None. Saves the WAV file to the specified path.
    """
    try: 
        # Load the mp3 file
        audio = AudioSegment.from_mp3(mp3_source_path)
        logger.debug(f"File duration: {audio.duration_seconds:.0f} seconds")
        # Set the frame rate to 16000 Hz (16 kHz)
        audio = audio.set_frame_rate(16000)
        # Set the number of channels to 1 (mono) - good practice for speech recognition, to simplify the audio data
        audio = audio.set_channels(1)
        # Export the result as a wave file
        audio.export(wav_dest_path, format="wav")
    except Exception as e:
        logger.error(f"Error converting to WAV: {e}")
        raise


def transcribe_youtube_video(youtube_url: str, working_dir: str, model_size: str) -> None:
    """
    Transcribes a YouTube video downloading its audio file and then transcripting it to stdout.

    Args:
        youtube_url: The url of the YouTube video to transcribe
        working_dir: The folder (temporary or permanent) where to save audio files
        model_size: The size of the Whisper model to use.
    """

    logger.info(f"Starting transcription of '{youtube_url}' in {working_dir}")

    # Creates the working dir if it doesn't exists
    Path(working_dir).mkdir(parents=True, exist_ok=True)

    # Download only the audio of the video, and convert it on-the-fly to mp3
    source_mp3_file_path = download_youtube_audio(youtube_url, working_dir)   
    logger.debug(f"Mp3 audio saved to {source_mp3_file_path}")

    # Convert MP3 to WAV if needed
    wav_file = Path(source_mp3_file_path).with_suffix(".wav")
    if not wav_file.exists():
        logger.info(f"Converting to WAV format...")
        encode_to_wav_file(source_mp3_file_path, str(wav_file))

    logger.debug(f"Starting transcription of '{Path(wav_file).name}' using whisper.cpp library...")

    try:
        models_dir = Path("whisper_models")
        if not models_dir.exists():
            logger.info(f"Creating directory for whisper models: {models_dir}")
            models_dir.mkdir()

        wav_file = Path(wav_file)

        model = Model(model_size, models_dir=str(models_dir))
        logger.debug("Transcribing with whisper.cpp...")
        start_time = time.time()

        segments = model.transcribe(str(wav_file), language=None, translate=False, print_progress=False)

        #print(f"** {Path(audio_path).stem} **\n")
        logger.info("-- Transcription --")
        for segment in segments:
            print(segment.text, end=" ", flush=True)
        print()
        logger.info("-- End Transcription --")

        time_for_transcription = time.time() - start_time
        logger.info(f"Transcription completed in {time_for_transcription:.0f} seconds.")

        logger.debug(f"Clean up WAV file at {wav_file}")
        wav_file.unlink()

    except Exception as e:
        logger.error(f"Error processing {wav_file}: {str(e)}")
        raise


def main() -> int:
    """
    Main function to process podcast files.
    """
    
    parser = argparse.ArgumentParser(
        description="This script transcribes a YouTube video using the pywhispercpp library."
    )
    parser.add_argument(
        "--audio-dir",
        help="Directory to save the downloaded audio file. If not specified, a temporary directory is used."
    )
    parser.add_argument(
        "--model",
        default="medium",
        choices=["tiny", "base", "small", "medium", "large-v1", "large-v2", "large-v3"],
        help="Whisper model size to use"
        )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set the logging level"
        )
    parser.add_argument(
        "--yt",
        help="URL of the YouTube video to transcribe"
    )
    
    args = parser.parse_args()
    
    # Set up logging with the specified level
    setup_logging(getattr(logging, args.log_level))

    if not args.yt:
        print("Missing mandatory param --yt.")
        return 1
    
    if not args.audio_dir:
        with tempfile.TemporaryDirectory() as tmpdir:
            logger.debug(f"Saving temp files in {tmpdir}")
            transcribe_youtube_video(args.yt, tmpdir, args.model)
            # all files under the temp dir are deleted, together with the whole dir

    else:
        output_dir = args.audio_dir
        output_dir = "wavfiles"
        logger.debug(f"Saving files in {output_dir}")
        transcribe_youtube_video(args.yt, output_dir, args.model)

    return 0



if __name__ == "__main__":
    main()
