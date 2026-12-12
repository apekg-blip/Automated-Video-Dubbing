
from pathlib import Path
import subprocess
import time
import json


def get_media_info(file_path):
    """Retrieve media information using FFprobe."""

    command = [
        "ffprobe",
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(file_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    return json.loads(result.stdout)


def generate_dubbed_video(
    video_path,
    audio_path,
    output_dir="outputs"
):
    """Replace original audio with synchronized English audio."""

    video_path = Path(video_path)
    audio_path = Path(audio_path)

    if not video_path.is_file():
        raise FileNotFoundError(video_path)

    if not audio_path.is_file():
        raise FileNotFoundError(audio_path)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = (
        output_dir
        / f"{video_path.stem}_english_dubbed.mp4"
    )

    print("\n[STEP 6] Generating final dubbed video...")

    start_time = time.perf_counter()

    command = [
        "ffmpeg",
        "-y",

        "-i", str(video_path),
        "-i", str(audio_path),

        "-map", "0:v:0",
        "-map", "1:a:0",

        "-c:v", "copy",

        "-c:a", "aac",
        "-b:a", "128k",

        "-af", "apad",
        "-shortest",

        "-metadata:s:a:0", "language=eng",

        "-movflags", "+faststart",

        str(output_path)
    ]

    subprocess.run(
        command,
        check=True
    )

    if not output_path.is_file():
        raise RuntimeError("Video generation failed.")

    media_info = get_media_info(output_path)

    streams = media_info["streams"]

    has_video = any(
        stream["codec_type"] == "video"
        for stream in streams
    )

    has_audio = any(
        stream["codec_type"] == "audio"
        for stream in streams
    )

    if not has_video or not has_audio:
        raise RuntimeError(
            "Output is missing video or audio."
        )

    duration = float(
        media_info["format"]["duration"]
    )

    file_size = (
        output_path.stat().st_size
        / (1024 * 1024)
    )

    elapsed_time = time.perf_counter() - start_time

    print("\nFinal dubbed video generated successfully!")
    print(f"Duration: {duration:.2f} seconds")
    print(f"File size: {file_size:.2f} MB")
    print(f"Processing time: {elapsed_time:.2f} seconds")
    print(f"Output saved at: {output_path}")

    return str(output_path)


if __name__ == "__main__":

    videos = sorted(
        Path("downloads").glob("*.mp4")
    )

    audios = sorted(
        Path("temp").rglob(
            "synchronized_english.wav"
        )
    )

    if not videos or not audios:
        print("Required video or audio files not found.")
        raise SystemExit(1)

    print("Available original videos:")

    for index, video in enumerate(videos, start=1):
        print(f"{index}. {video.name}")

    try:

        video_choice = int(
            input("\nSelect video number: ")
        )

        if not 1 <= video_choice <= len(videos):
            raise ValueError("Invalid video selection.")

        print("\nAvailable synchronized audio files:")

        for index, audio in enumerate(audios, start=1):
            print(f"{index}. {audio.parent.name}")

        audio_choice = int(
            input("\nSelect audio number: ")
        )

        if not 1 <= audio_choice <= len(audios):
            raise ValueError("Invalid audio selection.")

        generate_dubbed_video(
            videos[video_choice - 1],
            audios[audio_choice - 1]
        )

    except Exception as error:
        print(f"Error: {error}")
        raise SystemExit(1)
