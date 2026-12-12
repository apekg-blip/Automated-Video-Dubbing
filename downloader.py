
from pathlib import Path
import yt_dlp


def download_video(url, output_dir="downloads"):
    """Download a YouTube video and return its file path."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n[STEP 1] Downloading YouTube video...")

    options = {
        "format": (
            "bv[height<=480][ext=mp4][vcodec^=avc1]"
            "+ba[ext=m4a]/"
            "b[height<=480][ext=mp4][vcodec^=avc1]"
        ),
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": False,
        "retries": 5,
        "fragment_retries": 5,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)

        video_path = output_dir / f"{info['id']}.mp4"

        if not video_path.is_file():
            raise FileNotFoundError(
                f"Downloaded video not found: {video_path}"
            )

        print("\nDownload completed successfully!")
        print(f"Title: {info.get('title', 'Unknown')}")
        print(f"Duration: {info.get('duration', 0)} seconds")
        print(f"Saved at: {video_path}")

        return str(video_path)


if __name__ == "__main__":
    url = input("Enter YouTube video URL: ").strip()

    try:
        download_video(url)
    except Exception as error:
        print(f"\nDownload failed: {error}")
        raise SystemExit(1)
