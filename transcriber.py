
from pathlib import Path
import json
import time

from faster_whisper import WhisperModel
from tqdm import tqdm


def translate_audio(
    audio_path,
    output_dir="transcripts",
    model_size="small"
):
    """Translate speech into English with timestamps."""

    audio_path = Path(audio_path)

    if not audio_path.is_file():
        raise FileNotFoundError(
            f"Audio file not found: {audio_path}"
        )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    transcript_path = (
        output_dir / f"{audio_path.stem}_english.json"
    )

    print("\n[STEP 3] Speech recognition and translation...")
    print(f"Loading Whisper model: {model_size}")

    start_time = time.perf_counter()

    model = WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8",
        cpu_threads=6
    )

    print("Model loaded successfully!")
    print("Detecting language and translating...")

    segments, info = model.transcribe(
        str(audio_path),
        task="translate",
        beam_size=3,
        vad_filter=True,
        condition_on_previous_text=False
    )

    print(f"Detected language: {info.language}")
    print(
        f"Language confidence: "
        f"{info.language_probability:.2%}"
    )

    translated_segments = []

    with tqdm(
        total=info.duration,
        desc="Translating",
        unit="s"
    ) as progress:

        for segment in segments:

            text = segment.text.strip()

            if text:
                translated_segments.append({
                    "id": len(translated_segments),
                    "start": round(segment.start, 3),
                    "end": round(segment.end, 3),
                    "text": text
                })

                tqdm.write(
                    f"[{segment.start:.2f}s - "
                    f"{segment.end:.2f}s] {text}"
                )

            progress.update(
                max(
                    0,
                    min(segment.end, info.duration)
                    - progress.n
                )
            )

        progress.update(
            max(0, info.duration - progress.n)
        )

    elapsed_time = time.perf_counter() - start_time

    if not translated_segments:
        raise RuntimeError("No speech segments detected.")

    result = {
        "source_audio": str(audio_path),
        "source_language": info.language,
        "target_language": "en",
        "duration": info.duration,
        "model": model_size,
        "processing_time_seconds": round(elapsed_time, 2),
        "segments": translated_segments
    }

    with open(
        transcript_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nTranslation completed successfully!")
    print(f"Total segments: {len(translated_segments)}")
    print(f"Processing time: {elapsed_time:.2f} seconds")
    print(f"Transcript saved at: {transcript_path}")

    return str(transcript_path)


if __name__ == "__main__":

    audio_files = sorted(
        Path("temp").glob("*_audio.wav")
    )

    if not audio_files:
        print("No extracted audio files found.")
        raise SystemExit(1)

    print("Available audio files:")

    for index, audio in enumerate(audio_files, start=1):
        print(f"{index}. {audio.name}")

    try:
        choice = int(input("\nSelect audio number: "))

        if not 1 <= choice <= len(audio_files):
            raise ValueError("Invalid audio number.")

        translate_audio(audio_files[choice - 1])

    except Exception as error:
        print(f"Error: {error}")
        raise SystemExit(1)
