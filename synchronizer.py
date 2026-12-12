
from pathlib import Path
import json
import subprocess
import time
import wave

import numpy as np
from tqdm import tqdm


SAMPLE_RATE = 24000


def get_audio_duration(audio_path):
    """Measure audio duration using FFprobe."""

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


def build_atempo_filter(speed):
    """Build a chain of valid FFmpeg tempo filters."""

    filters = []

    while speed > 2.0:
        filters.append("atempo=2.0")
        speed /= 2.0

    filters.append(f"atempo={speed:.6f}")

    return ",".join(filters)


def decode_audio(audio_path, speed=1.0):
    """Decode MP3 into mono PCM audio samples."""

    command = [
        "ffmpeg",
        "-v", "error",
        "-i", str(audio_path)
    ]

    if speed > 1.001:
        command.extend([
            "-af", build_atempo_filter(speed)
        ])

    command.extend([
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "pipe:1"
    ])

    result = subprocess.run(
        command,
        capture_output=True,
        check=True
    )

    return np.frombuffer(
        result.stdout,
        dtype="<i2"
    )


def synchronize_audio(manifest_path):
    """Place English speech on the original timeline."""

    manifest_path = Path(manifest_path)

    with open(
        manifest_path,
        "r",
        encoding="utf-8"
    ) as file:
        manifest = json.load(file)

    duration = float(manifest["duration"])

    segments = sorted(
        manifest["segments"],
        key=lambda segment: segment["start"]
    )

    if duration <= 0 or not segments:
        raise RuntimeError("Invalid speech manifest.")

    print("\n[STEP 5] Synchronizing English audio...")

    start_time = time.perf_counter()

    total_samples = round(duration * SAMPLE_RATE)

    timeline = np.zeros(
        total_samples,
        dtype=np.int16
    )

    accelerated_segments = 0
    high_speed_segments = 0
    trimmed_segments = 0
    inserted_segments = 0

    for index, segment in enumerate(
        tqdm(
            segments,
            desc="Synchronizing",
            unit="segment"
        )
    ):

        start = max(0.0, float(segment["start"]))
        end = min(duration, float(segment["end"]))

        # Allow up to 0.75 seconds of available silence
        # without overlapping the next speech segment.
        if index + 1 < len(segments):

            next_start = float(
                segments[index + 1]["start"]
            )

            end = min(
                end + 0.75,
                next_start,
                duration
            )

        else:
            end = min(end + 0.75, duration)

        start_sample = round(start * SAMPLE_RATE)
        end_sample = round(end * SAMPLE_RATE)

        available_samples = end_sample - start_sample

        if available_samples <= 0:
            raise RuntimeError(
                f"Invalid time slot for segment "
                f"{segment['id']}"
            )

        available_duration = (
            available_samples / SAMPLE_RATE
        )

        audio_path = Path(segment["audio_path"])

        if not audio_path.is_file():
            raise FileNotFoundError(audio_path)

        original_duration = get_audio_duration(
            audio_path
        )

        speed = max(
            1.0,
            original_duration / available_duration
        )

        if speed > 1.001:
            accelerated_segments += 1

        if speed > 1.5:
            high_speed_segments += 1

        samples = decode_audio(
            audio_path,
            speed
        )

        if samples.size == 0:
            raise RuntimeError(
                f"Empty decoded audio: {audio_path}"
            )

        if len(samples) > available_samples:

            trimmed_segments += 1
            samples = samples[:available_samples]

        # Reject digitally silent speech segments.
        if not np.any(samples):
            raise RuntimeError(
                f"Silent audio segment: {audio_path}"
            )

        stop_sample = start_sample + len(samples)

        # Insert every segment at its absolute timestamp.
        timeline[start_sample:stop_sample] = samples

        inserted_segments += 1

    # Validate that every speech segment was inserted.
    if inserted_segments != len(segments):
        raise RuntimeError(
            f"Only {inserted_segments} of "
            f"{len(segments)} segments inserted."
        )

    if not np.any(timeline):
        raise RuntimeError(
            "The synchronized audio is completely silent."
        )

    output_path = (
        manifest_path.parent
        / "synchronized_english.wav"
    )

    temporary_path = (
        manifest_path.parent
        / "synchronized_english.tmp.wav"
    )

    with wave.open(str(temporary_path), "wb") as wav_file:

        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(timeline.tobytes())

    temporary_path.replace(output_path)

    elapsed_time = time.perf_counter() - start_time

    print("\nAudio synchronization completed!")
    print(f"Total segments: {len(segments)}")
    print(f"Inserted segments: {inserted_segments}")
    print(f"Accelerated segments: {accelerated_segments}")
    print(f"High-speed segments: {high_speed_segments}")
    print(f"Trimmed segments: {trimmed_segments}")
    print(f"Final audio duration: {duration:.2f} seconds")
    print(f"Processing time: {elapsed_time:.2f} seconds")
    print(f"Saved at: {output_path}")

    return str(output_path)


if __name__ == "__main__":

    manifests = sorted(
        Path("temp").rglob("speech_manifest.json")
    )

    if not manifests:
        print("No speech manifests found.")
        raise SystemExit(1)

    print("Available speech manifests:")

    for index, manifest in enumerate(
        manifests,
        start=1
    ):
        print(f"{index}. {manifest.parent.name}")

    try:
        choice = int(
            input("\nSelect speech manifest number: ")
        )

        if not 1 <= choice <= len(manifests):
            raise ValueError("Invalid selection.")

        synchronize_audio(manifests[choice - 1])

    except Exception as error:
        print(f"Error: {error}")
        raise SystemExit(1)
