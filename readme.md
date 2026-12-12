# Automated AI Video Dubbing System

An automated Python-based pipeline that converts non-English YouTube videos into English-dubbed videos using AI-powered speech recognition, translation, neural speech synthesis, and timestamp-based audio synchronization.

Developed as part of the Agentic AI Developer Internship Assignment for Idea Labs Digital.

## Project Overview

The system accepts a YouTube video URL and automatically generates an English-dubbed MP4 video while preserving the original visual content.

The pipeline integrates multiple AI models and multimedia processing tools into a modular workflow, eliminating the need for manual transcription, translation, voice recording, and audio editing.

## Key Features

- Automated YouTube video downloading.
- Audio extraction and preprocessing.
- Multilingual speech recognition and English translation.
- Natural English speech synthesis using neural voices.
- Timestamp-based audio synchronization.
- Dynamic speech duration adjustment.
- Concurrent speech synthesis for improved efficiency.
- Checkpoint-based recovery and intermediate file caching.
- Original video preservation without video re-encoding.
- Configurable AI model and English voice.
- Real-time processing progress.
- Automatic generation of processing-time reports.
- Command-line and interactive execution support.

## System Architecture

```mermaid
flowchart TD
    A[YouTube URL] --> B[Video Downloader]
    B --> C[Audio Extraction]
    C --> D[Faster-Whisper Translation]
    D --> E[Timestamped English Transcript]
    E --> F[Edge-TTS Speech Synthesis]
    F --> G[Audio Synchronization]
    G --> H[FFmpeg Video Generation]
    B --> H
    H --> I[English Dubbed MP4]
    H --> J[Processing Report]
```

## Technology Stack

| Technology | Application |
|---|---|
| Python | Core application and pipeline orchestration |
| yt-dlp | YouTube video downloading |
| Faster-Whisper | Speech recognition and English translation |
| CTranslate2 | Optimized AI model inference |
| Edge-TTS | Neural English speech synthesis |
| FFmpeg | Audio extraction, processing and video generation |
| FFprobe | Multimedia metadata and output validation |
| NumPy | Sample-level audio timeline construction |
| Asyncio | Concurrent speech synthesis |
| tqdm | Real-time progress monitoring |
| JSON | Intermediate data and processing reports |

## Project Structure

```text
Automated-Video-Dubbing/
│
├── main.py
├── downloader.py
├── audio_processor.py
├── transcriber.py
├── synthesizer.py
├── synchronizer.py
├── video_processor.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── downloads/
├── temp/
├── transcripts/
└── outputs/
```

The working directories are created automatically during execution and are excluded from version control.

## Module Description

| Module | Responsibility |
|---|---|
| main.py | Central pipeline orchestration, CLI configuration and performance reporting |
| downloader.py | Downloads the source YouTube video |
| audio_processor.py | Extracts and converts audio into 16 kHz mono WAV |
| transcriber.py | Detects source language and generates timestamped English translations |
| synthesizer.py | Converts translated segments into neural English speech |
| synchronizer.py | Aligns synthesized speech with the original audio timeline |
| video_processor.py | Combines original video with synchronized English audio |

## Installation

### Prerequisites

- Python 3.9 or later, subject to dependency compatibility
- FFmpeg and FFprobe
- Git (for cloning the repository)
- Stable internet connection
- Sufficient storage for intermediate and output media files

A dedicated GPU is not required for the default CPU-based implementation.

### 1. Clone the repository

```bash
git clone https://github.com/apekg-blip/Automated-Video-Dubbing.git
cd Automated-Video-Dubbing
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

For Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install Python dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Install FFmpeg

On Windows, FFmpeg can be installed using:

```powershell
winget install Gyan.FFmpeg
```

Verify the installation:

```bash
ffmpeg -version
ffprobe -version
```

## Usage

### Interactive execution

```bash
python main.py
```

Enter the YouTube video URL when prompted.

### Command-line execution

```bash
python main.py "YOUTUBE_VIDEO_URL"
```

### Configurable Whisper model

```bash
python main.py "YOUTUBE_VIDEO_URL" --model small
```

For faster inference with a potential reduction in translation accuracy:

```bash
python main.py "YOUTUBE_VIDEO_URL" --model base
```

### Custom English voice

```bash
python main.py "YOUTUBE_VIDEO_URL" --voice en-US-GuyNeural
```

### Concurrent speech synthesis

```bash
python main.py "YOUTUBE_VIDEO_URL" --concurrency 4
```

### Recompute selected intermediate stages

```bash
python main.py "YOUTUBE_VIDEO_URL" --force
```

The force option recomputes audio extraction, translation, and synchronization without explicitly deleting previously downloaded videos or cached speech segments.

## Processing Workflow

### Stage 1: Video Download

The source video is downloaded using yt-dlp. The system prefers H.264 MP4 video streams with a maximum resolution of 480p to reduce storage requirements and processing overhead.

### Stage 2: Audio Extraction

FFmpeg extracts the original audio and converts it into a mono, 16 kHz PCM WAV file suitable for speech recognition.

### Stage 3: Speech Recognition and Translation

Faster-Whisper automatically detects the source language and translates speech directly into English.

The default configuration uses the multilingual Small model with INT8 quantization for CPU-based inference.

Voice Activity Detection helps identify speech regions and reduce unnecessary processing of silent portions.

Each translated segment contains:

- Segment identifier
- Starting timestamp
- Ending timestamp
- English translated text

The translated segments are stored in a structured JSON file.

### Stage 4: Neural Speech Synthesis

Edge-TTS generates English speech for individual translated segments.

The default voice is `en-IN-PrabhatNeural`.

Asynchronous processing enables multiple speech synthesis requests to run concurrently. Retry mechanisms and intermediate caching improve resilience against temporary network failures.

### Stage 5: Audio Synchronization

The synthesized audio segments are decoded and positioned on a sample-level audio timeline according to their original timestamps.

FFmpeg's atempo filter adjusts speech duration when necessary, while NumPy constructs the synchronized audio waveform.

This approach prevents cumulative timing drift by aligning segments to absolute timestamps rather than simply concatenating them.

### Stage 6: Final Video Generation

FFmpeg combines the original video stream with the synchronized English audio.

Video stream copying preserves the original visual content without unnecessary video re-encoding.

The final MP4 file is validated to ensure that both video and audio streams are present.

## Checkpoint-Based Recovery

The system retains intermediate artifacts to reduce redundant processing when execution is interrupted.

Depending on the completed stages, subsequent executions can reuse:

- Downloaded source video
- Extracted audio
- Completed English transcript
- Previously synthesized speech segments
- Synchronized audio

Speech synthesis supports segment-level caching. Translation recovery currently operates at the completed-stage level.

## Output Files

The final dubbed video and its processing report are stored in the outputs directory.

```text
outputs/
├── VIDEO_ID_english_dubbed.mp4
└── VIDEO_ID_english_dubbed_report.json
```

The processing report contains:

- Source video URL
- Detected source language
- Video duration
- Selected Whisper model
- Selected English voice
- Number of translated segments
- Individual stage processing times
- Total execution time
- Reused processing stages
- Real-time factor

Cached executions may have significantly shorter processing times than fresh executions.

## Technical Design Decisions

| Decision | Rationale |
|---|---|
| Modular Python architecture | Improves maintainability, testing and reusability |
| Faster-Whisper with INT8 | Reduces CPU inference overhead |
| Direct speech-to-English translation | Avoids a separate translation service |
| Neural TTS | Produces more natural speech than traditional robotic synthesis |
| Asynchronous synthesis | Improves throughput |
| Absolute timestamp alignment | Reduces cumulative synchronization errors |
| Video stream copying | Preserves visuals and avoids expensive video re-encoding |
| Intermediate caching | Reduces repeated computation after interruptions |

## Development and Testing Environment

| Component | Specification |
|---|---|
| Operating System | Windows |
| Processor | Intel Core i5-1235U |
| RAM | 16 GB |
| Graphics | Intel Iris Xe integrated graphics |
| Inference Device | CPU |
| Quantization | INT8 |
| Development Environment | Visual Studio Code |

## Testing and Evaluation

The individual modules and integrated pipeline were successfully tested using a short Hindi voiceover video.

The system is also being evaluated on longer educational videos to assess translation quality, synchronization, reliability and scalability.

| Test | Source Duration | Status |
|---|---|---|
| Short voiceover video | Approximately 1 minute 48 seconds | Completed |
| Indian Economy educational video | 30 minutes 33 seconds | Planned |
| Bharat Ka Manchitra educational video | Approximately 2 hours 16 minutes | Processing |

Long-duration processing results will be updated after execution and output verification.

## Current Limitations

- Translation accuracy depends on source audio quality, pronunciation, accents and model capability.
- Code-switching and specialized terminology may introduce translation errors.
- Rapid speech can require significant acceleration of synthesized segments.
- The system performs timestamp-based synchronization rather than visual lip synchronization.
- The default implementation uses a single English voice.
- Original background music and sound effects are not independently preserved.
- Edge-TTS requires internet connectivity and depends on external service availability.
- Interrupted transcription must be restarted if the completed transcript has not been saved.
- Cached artifacts are assumed to correspond to unchanged source media.

## Future Enhancements

- Speaker diarization and speaker-specific voice assignment.
- Consent-based voice cloning.
- Background audio separation and preservation.
- Context-aware translation refinement.
- Improved adaptive speech timing.
- GPU-accelerated inference.
- Segment-level transcription checkpoints.
- Batch video processing.
- Graphical or web-based user interface.

## Responsible Usage

Users should process only videos they own or have appropriate permission to download, modify and redistribute. Generated dubbed videos should be identified as AI-generated translations.

## Author

**Apeksha Vilas Garje**

Final-Year B.Tech — Electronics and Telecommunication Engineering  
Minor in Artificial Intelligence  
Government College of Engineering, Amravati

GitHub: [apekg-blip](https://github.com/apekg-blip)

---

Developed as an automated AI-powered multimedia processing solution combining speech recognition, translation, neural speech synthesis and digital audio processing.