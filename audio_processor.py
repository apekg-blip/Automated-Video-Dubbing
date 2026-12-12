
from pathlib import Path
import subprocess


def extract_audio(video_path, output_dir="temp"):
    """Extract speech audio from a video as a 16 kHz mono WAV."""

    video_path = Path(video_path)

    if not video_path.is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio_path = output_dir / f"{video_path.stem}_audio.wav"

    print("\n[STEP 2] Extracting audio from video...")

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(audio_path)
    ]

    subprocess.run(command, check=True)

    if not audio_path.is_file() or audio_path.stat().st_size <= 44:
        raise RuntimeError("Audio extraction failed.")

    print("\nAudio extraction completed successfully!")
    print(f"Saved at: {audio_path}")

    return str(audio_path)


if __name__ == "__main__":

    videos = sorted(Path("downloads").glob("*.mp4"))

    if not videos:
        print("No downloaded videos found.")
        raise SystemExit(1)

    print("Available videos:")

    for index, video in enumerate(videos, start=1):
        print(f"{index}. {video.name}")

    try:
        choice = int(input("\nSelect video number: "))

        if not 1 <= choice <= len(videos):
            raise ValueError("Invalid video number.")

        extract_audio(videos[choice - 1])

    except Exception as error:
        print(f"Error: {error}")
        raise SystemExit(1)
