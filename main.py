
from pathlib import Path
import argparse
import json
import time
from datetime import datetime

from downloader import download_video
from audio_processor import extract_audio
from transcriber import translate_audio
from synthesizer import synthesize_speech
from synchronizer import synchronize_audio
from video_processor import generate_dubbed_video


def format_time(seconds):
    """Convert seconds into readable time."""

    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def run_pipeline(
    url,
    model_size="small",
    voice="en-IN-PrabhatNeural",
    concurrency=4,
    force=False
):
    """Execute the complete automated dubbing pipeline."""

    pipeline_start = time.perf_counter()

    stage_times = {}
    reused_stages = []

    print("\n" + "=" * 60)
    print("       AUTOMATED AI VIDEO DUBBING SYSTEM")
    print("=" * 60)

    print(f"Source URL: {url}")
    print(f"Whisper model: {model_size}")
    print(f"English voice: {voice}")
    print(f"TTS concurrency: {concurrency}")

    print("=" * 60)

    # STEP 1: Download video

    start = time.perf_counter()

    video_path = Path(download_video(url))

    stage_times["video_download"] = round(
        time.perf_counter() - start, 2
    )

    # STEP 2: Extract audio

    start = time.perf_counter()

    expected_audio = (
        Path("temp")
        / f"{video_path.stem}_audio.wav"
    )

    if (
        not force
        and expected_audio.is_file()
        and expected_audio.stat().st_size > 44
    ):
        print("\n[STEP 2] Reusing extracted audio.")
        audio_path = expected_audio
        reused_stages.append("audio_extraction")

    else:
        audio_path = Path(
            extract_audio(video_path)
        )

    stage_times["audio_extraction"] = round(
        time.perf_counter() - start, 2
    )

    # STEP 3: Translate speech

    start = time.perf_counter()

    expected_transcript = (
        Path("transcripts")
        / f"{audio_path.stem}_english.json"
    )

    valid_cache = False

    if not force and expected_transcript.is_file():

        try:
            with open(
                expected_transcript,
                "r",
                encoding="utf-8"
            ) as file:
                cached_data = json.load(file)

            valid_cache = (
                cached_data.get("model") == model_size
                and bool(cached_data.get("segments"))
            )

        except (OSError, ValueError):
            valid_cache = False

    if valid_cache:

        print("\n[STEP 3] Reusing translated transcript.")

        transcript_path = expected_transcript

        reused_stages.append("speech_translation")

    else:

        transcript_path = Path(
            translate_audio(
                audio_path,
                model_size=model_size
            )
        )

    stage_times["speech_translation"] = round(
        time.perf_counter() - start, 2
    )

    # STEP 4: Generate English speech

    start = time.perf_counter()

    manifest_path = Path(
        synthesize_speech(
            transcript_path,
            voice=voice,
            concurrency=concurrency
        )
    )

    stage_times["speech_synthesis"] = round(
        time.perf_counter() - start, 2
    )

    # STEP 5: Synchronize audio

    start = time.perf_counter()

    synchronized_audio = (
        manifest_path.parent
        / "synchronized_english.wav"
    )

    if (
        not force
        and synchronized_audio.is_file()
        and synchronized_audio.stat().st_size > 44
    ):

        print("\n[STEP 5] Reusing synchronized audio.")

        reused_stages.append("audio_synchronization")

    else:

        synchronized_audio = Path(
            synchronize_audio(manifest_path)
        )

    stage_times["audio_synchronization"] = round(
        time.perf_counter() - start, 2
    )

    # STEP 6: Generate final dubbed video

    start = time.perf_counter()

    output_path = Path(
        generate_dubbed_video(
            video_path,
            synchronized_audio
        )
    )

    stage_times["video_generation"] = round(
        time.perf_counter() - start, 2
    )

    # Calculate total processing time

    total_time = round(
        time.perf_counter() - pipeline_start, 2
    )

    with open(
        transcript_path,
        "r",
        encoding="utf-8"
    ) as file:
        transcript = json.load(file)

    video_duration = transcript["duration"]

    # Generate processing report

    report = {
        "project": "Automated AI Video Dubbing",
        "completed_at": datetime.now().isoformat(),
        "source_url": url,
        "source_video": str(video_path),
        "output_video": str(output_path),
        "source_language": transcript["source_language"],
        "target_language": "English",
        "video_duration_seconds": video_duration,
        "video_duration_formatted": format_time(
            video_duration
        ),
        "whisper_model": model_size,
        "tts_voice": voice,
        "total_segments": len(transcript["segments"]),
        "stage_processing_times_seconds": stage_times,
        "total_processing_time_seconds": total_time,
        "total_processing_time_formatted": format_time(
            total_time
        ),
        "reused_stages": reused_stages,
        "real_time_factor": round(
            total_time / video_duration, 3
        )
    }

    report_path = output_path.with_name(
        f"{output_path.stem}_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Display final summary

    print("\n" + "=" * 60)
    print("          DUBBING COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(
        f"Source language: "
        f"{transcript['source_language']}"
    )

    print(
        f"Original duration: "
        f"{format_time(video_duration)}"
    )

    print(
        f"Total speech segments: "
        f"{len(transcript['segments'])}"
    )

    print("\nProcessing time by stage:")

    for stage, seconds in stage_times.items():

        print(
            f"  {stage:<25} "
            f"{seconds:>10.2f} seconds"
        )

    print("-" * 60)

    print(f"Total processing time: {total_time:.2f} s")

    print(
        f"Formatted processing time: "
        f"{format_time(total_time)}"
    )

    print(
        f"Real-time factor: "
        f"{total_time / video_duration:.3f}x"
    )

    if reused_stages:
        print("\nReused stages:")
        for stage in reused_stages:
            print(f"  - {stage}")

    print(f"\nFinal video: {output_path}")
    print(f"Processing report: {report_path}")

    print("=" * 60)

    return str(output_path)


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Automatically dub YouTube videos into English."
        )
    )

    parser.add_argument(
        "url",
        nargs="?",
        help="YouTube video URL"
    )

    parser.add_argument(
        "--model",
        default="small",
        choices=[
            "tiny",
            "base",
            "small",
            "medium",
            "large-v3"
        ],
        help="Whisper model size"
    )

    parser.add_argument(
        "--voice",
        default="en-IN-PrabhatNeural",
        help="Edge-TTS voice identifier"
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=4,
        help="Maximum concurrent TTS requests"
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Recompute audio, translation and synchronization"
    )

    args = parser.parse_args()

    if args.concurrency < 1:
        parser.error("Concurrency must be at least 1.")

    url = args.url

    if not url:
        url = input(
            "Enter YouTube video URL: "
        ).strip()

    if not url:
        print("Error: No URL provided.")
        raise SystemExit(1)

    try:

        run_pipeline(
            url=url,
            model_size=args.model,
            voice=args.voice,
            concurrency=args.concurrency,
            force=args.force
        )

    except KeyboardInterrupt:

        print("\nProcessing interrupted by user.")
        print("Completed intermediate files are retained.")
        raise SystemExit(1)

    except Exception as error:

        print(f"\nPipeline failed: {error}")
        print("Completed intermediate files are retained.")
        print("Resolve the error and run the command again.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
