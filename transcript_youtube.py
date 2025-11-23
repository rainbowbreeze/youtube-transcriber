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


def setup_logging(log_level=logging.INFO, enabled: bool = True):
    """
    Set up logging configuration.
    
    Args:
        log_level: The logging level to use (default: INFO)
        enabled: Whether logging is enabled.
    """
    global logger
    if not enabled:
        logging.basicConfig(level=logging.CRITICAL + 1)
        logger = logging.getLogger(__name__)
        logger.propagate = False
        return logger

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


def download_youtube_audio(url: str, output_path: str) -> tuple[str, str]:
    """
    Downloads the audio from a YouTube video.

    Args:
        url: The URL of the YouTube video.
        output_path: The directory to save the audio file.

    Returns:
        A tuple containing the path to the downloaded audio file and the sanitized video title.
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
        # No . between title and ext, because ext has already the . char
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
    }    
    """
    ydl_opts = {
        'final_ext': 'mp3',
        'format': 'ba[acodec^=mp3]/ba/b',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'nopostoverwrites': False,
            'preferredcodec': 'mp3',
            'preferredquality': '4'
        }],
        # In general, a outtmpl param such this one is used
        #  'outtmpl': os.path.join(output_path, '%(title)s-%(id)s.%(ext)s'),
        # and then, to get the name of the file created, the following command is used
        #  with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        #    info = ydl.extract_info(url, download=True)
        #    file_name: str = f"{info['title']}-{info['id']}.mp3"
        #  the .mp3 extension is added because above the final_ext format
        #   passed was .mp3
        # But there is a problem. Maybe because of the original title name
        #  or because some bug in the library (probably the former), the
        #  library saves the initial audio in m4a or other format to a file
        #  whit a name ending in a space.
        # The space is then not reflected in the info['title'], with trims
        #  it. Because of this, it's not possible to rebuild the correct
        #  final file name (the one ending in .mp3)
        # Example
        #  - YT video https://www.youtube.com/watch?v=iR2525712pM
        #  - The audio is saved first in $TMPDIR with name "Come si calcola la rendita del fondo pensione？-iR2525712pM.m4a"
        #    - Note the space at the end of the tile
        #  - The converted mp3 file is saved in $TMPDIR with name "Come si calcola la rendita del fondo pensione？-iR2525712pM.mp3"
        #    - The space is still present
        #  - But info['title'] returns "Come si calcola la rendita del fondo pensione?", without the space
        #  - So a f"{info['title']}-{info['id']}.mp3" returns "Come si calcola la rendita del fondo pensione?-iR2525712pM.mp3"
        #      without the space at the end of the title, so the original file name is lost.
        # To workaround this problem, only the id of the file is used to the outfile mp3 file,
        #  and then is manually renamed to the desired file name, with title.
        # Comment this code
        #'outtmpl': os.path.join(output_path, '%(title)s-%(id)s.%(ext)s'),
        # And using this one instead
        'outtmpl': os.path.join(output_path, '%(id)s.%(ext)s'),
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            original_audio_file_name: str = f"{info['id']}.mp3"
            dest_video_title: str = sanitize_filepath(f"{info['title']}-{info['id']}")
            dest_audio_file_name: str = f"{dest_video_title}.mp3"
            logger.info(f"Original audio file '{original_audio_file_name}', renamed audio file '{dest_audio_file_name}'")
            # Rename the output file with the extended file name and its title
            os.rename(
                os.path.join(output_path, original_audio_file_name),
                os.path.join(output_path, dest_audio_file_name)
            )
            final_audio_path = os.path.join(output_path, dest_audio_file_name)
            return final_audio_path, dest_video_title
    except yt_dlp.utils.DownloadError as e:
        logger.error(f"Error downloading video: {e}")
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred during download: {e}")
        raise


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


def transcribe_youtube_video(youtube_url: str, working_dir: str, model_size: str, to_file_arg: str | None) -> None:
    """
    Transcribes a YouTube video downloading its audio file and then transcripting it to stdout.

    Args:
        youtube_url: The url of the YouTube video to transcribe
        working_dir: The folder (temporary or permanent) where to save audio files
        model_size: The size of the Whisper model to use.
        to_file_arg: If and where to save the transcription to a file.
    """
    try:
        logger.info(f"Starting transcription of '{youtube_url}' in {working_dir}")

        # Creates the working dir if it doesn't exists
        Path(working_dir).mkdir(parents=True, exist_ok=True)

        # Download only the audio of the video, and convert it on-the-fly to mp3
        source_mp3_file_path, video_title = download_youtube_audio(youtube_url, working_dir)   
        logger.debug(f"Mp3 audio saved to {source_mp3_file_path}")

        # Convert MP3 to WAV if needed
        wav_file = Path(source_mp3_file_path).with_suffix(".wav")
        if not wav_file.exists():
            logger.info(f"Converting to WAV format...")
            encode_to_wav_file(source_mp3_file_path, str(wav_file))

        logger.debug(f"Starting transcription of '{Path(wav_file).name}' using whisper.cpp library...")

        models_dir = Path("whisper_models")
        if not models_dir.exists():
            logger.info(f"Creating directory for whisper models: {models_dir}")
            models_dir.mkdir()

        wav_file = Path(wav_file)

        model = Model(model_size, models_dir=str(models_dir))
        logger.debug("Transcribing with whisper.cpp...")
        start_time = time.time()

        segments = model.transcribe(str(wav_file), language=None, translate=False, print_progress=False)
        time_for_transcription = time.time() - start_time

        if to_file_arg is None:
            # Print to stdout
            logger.info("-- Transcription --")
            for segment in segments:
                print(segment.text.strip(), end=" ", flush=True)
            print()
            logger.info("-- End Transcription --")
            logger.info(f"Transcription completed in {time_for_transcription:.0f} seconds.")
        else:
            # Write to file
            if to_file_arg == "USE_VIDEO_TITLE":
                output_file_path = f"{video_title}.txt"
            else:
                output_file_path = to_file_arg
            
            logger.info(f"Writing transcription to '{output_file_path}'...")
            with open(output_file_path, "w", encoding="utf-8") as f:
                for segment in segments:
                    f.write(segment.text.strip())
                    f.write(" ")
            logger.info(f"Transcription completed in {time_for_transcription:.0f} seconds and saved to '{output_file_path}'.")

        logger.debug(f"Clean up WAV file at {wav_file}")
        wav_file.unlink()

    except Exception as e:
        # let the error bubble up to the main function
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
    parser.add_argument(
        "--tofile",
        nargs='?',
        const="USE_VIDEO_TITLE",
        default=None,
        help="Save transcription to a file. If no filename is provided, it uses the video title."
    )
    parser.add_argument(
        "--nologs",
        action="store_true",
        help="Suppress all logging output."
    )
    
    args = parser.parse_args()
    
    # Set up logging with the specified level
    setup_logging(getattr(logging, args.log_level), enabled=not args.nologs)

    if not args.yt:
        print("Missing mandatory param --yt.")
        return 1
    
    try:
        if not args.audio_dir:
            with tempfile.TemporaryDirectory() as tmpdir:
                logger.debug(f"Saving temp files in {tmpdir}")
                transcribe_youtube_video(args.yt, tmpdir, args.model, args.tofile)
                # all files under the temp dir are deleted, together with the whole dir

        else:
            output_dir = args.audio_dir
            logger.debug(f"Saving files in {output_dir}")
            transcribe_youtube_video(args.yt, output_dir, args.model, args.tofile)
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
