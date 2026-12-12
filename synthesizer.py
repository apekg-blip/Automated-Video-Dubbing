
from pathlib import Path
import asyncio
import hashlib
import json
import time

import edge_tts
from tqdm import tqdm


async def generate_segment(
    segment,
    output_dir,
    voice,
    semaphore
):
    """Generate English speech for one segment."""

    segment_id = segment["id"]
    text = segment["text"]

    audio_path = (
        output_dir / f"segment_{segment_id:05d}.mp3"
    )

    # Reuse successfully generated audio.
    if audio_path.exists() and audio_path.stat().st_size > 0:
        return str(audio_path)

    partial_path = audio_path.with_suffix(".part")

    async with semaphore:

        for attempt in range(3):

            try:
                communicate = edge_tts.Communicate(
                    text=text,
                    voice=voice,
                    rate="+0%",
                    volume="+0%",
                    pitch="+0Hz"
                )

                await communicate.save(str(partial_path))

                if partial_path.stat().st_size == 0:
                    raise RuntimeError("Empty audio file.")

                partial_path.replace(audio_path)

                return str(audio_path)

            except Exception as error:

                partial_path.unlink(missing_ok=True)

                if attempt == 2:
                    raise RuntimeError(
                        f"Segment {segment_id} failed: {error}"
                    ) from error

                await asyncio.sleep(2 ** (attempt + 1))


async def synthesize_async(
    transcript_path,
    output_dir="temp",
    voice="en-IN-PrabhatNeural",
    concurrency=4
):
    """Convert translated segments into English speech."""

    transcript_path = Path(transcript_path)

    with open(
        transcript_path,
        "r",
        encoding="utf-8"
    ) as file:
        transcript = json.load(file)

    segments = transcript["segments"]

    if not segments:
        raise RuntimeError("No translated segments found.")

    # Separate cached files by transcript and voice.
    cache_key = hashlib.sha256(
        transcript_path.read_bytes()
        + voice.encode("utf-8")
    ).hexdigest()[:12]

    speech_dir = (
        Path(output_dir)
        / f"{transcript_path.stem}_speech_{cache_key}"
    )

    speech_dir.mkdir(parents=True, exist_ok=True)

    print("\n[STEP 4] Generating English speech...")
    print(f"Selected voice: {voice}")
    print(f"Total segments: {len(segments)}")

    start_time = time.perf_counter()

    semaphore = asyncio.Semaphore(concurrency)

    async def process_segment(segment):

        audio_path = await generate_segment(
            segment,
            speech_dir,
            voice,
            semaphore
        )

        return {
            **segment,
            "audio_path": audio_path
        }

    tasks = [
        asyncio.create_task(process_segment(segment))
        for segment in segments
    ]

    results = []
    errors = []

    with tqdm(
        total=len(tasks),
        desc="Generating speech",
        unit="segment"
    ) as progress:

        for task in asyncio.as_completed(tasks):

            try:
                result = await task
                results.append(result)

            except Exception as error:
                errors.append(str(error))
                tqdm.write(str(error))

            finally:
                progress.update(1)

    if errors:
        raise RuntimeError(
            f"{len(errors)} segments failed. "
            "Run again to reuse completed segments."
        )

    # Restore the original chronological order.
    results.sort(key=lambda item: item["id"])

    elapsed_time = time.perf_counter() - start_time

    manifest = {
        "source_language": transcript["source_language"],
        "target_language": "en",
        "duration": transcript["duration"],
        "voice": voice,
        "processing_time_seconds": round(elapsed_time, 2),
        "segments": results
    }

    manifest_path = speech_dir / "speech_manifest.json"

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nEnglish speech generation completed!")
    print(f"Generated segments: {len(results)}")
    print(f"Processing time: {elapsed_time:.2f} seconds")
    print(f"Audio folder: {speech_dir}")
    print(f"Manifest saved at: {manifest_path}")

    return str(manifest_path)


def synthesize_speech(
    transcript_path,
    output_dir="temp",
    voice="en-IN-PrabhatNeural",
    concurrency=4
):
    """Synchronous wrapper for the main pipeline."""

    return asyncio.run(
        synthesize_async(
            transcript_path,
            output_dir,
            voice,
            concurrency
        )
    )


if __name__ == "__main__":

    transcripts = sorted(
        Path("transcripts").glob("*_english.json")
    )

    if not transcripts:
        print("No translated transcripts found.")
        raise SystemExit(1)

    print("Available transcripts:")

    for index, transcript in enumerate(
        transcripts, start=1
    ):
        print(f"{index}. {transcript.name}")

    try:
        choice = int(input("\nSelect transcript number: "))

        if not 1 <= choice <= len(transcripts):
            raise ValueError("Invalid transcript number.")

        synthesize_speech(transcripts[choice - 1])

    except Exception as error:
        print(f"Error: {error}")
        raise SystemExit(1)
