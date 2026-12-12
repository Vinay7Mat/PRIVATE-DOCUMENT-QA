# Recording notes

Run this Streamlit app from examples/checklist to upload a meeting recording,
inspect a timestamped transcript and optionally generate summaries and tasks.
It reads the first audio track only. Video frames are never analyzed.

## Set up once

Use Python 3.11 in a virtual environment. Install the packages and download
the two models while online. The base model is smaller than turbo.

    python -m pip install -r requirements-media.txt
    python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
    ollama pull qwen3.5:0.8b

## Run locally

    python -m streamlit run recording_app.py --server.address 127.0.0.1 --browser.gatherUsageStats false

Choose the Whisper model you installed, upload a trusted recording, then
select **Transcribe locally**. Use **Download transcript** to save the text
without running Ollama. For notes, start Ollama and select **Generate summary
and tasks**. The JSON download includes transcript segments, summaries,
accepted tasks, source quotes, timestamps in seconds and a rejected task count.

Supported inputs include MP3, WAV, FLAC, M4A, MP4, MOV, MKV and WebM.
Limit uploads to 100 MiB and 10 minutes of audio. Bundled FFmpeg reads a
temporary file that is removed after decoding. Streamlit keeps results in
session memory. Use this prototype on your own machine with trusted media.

Whisper reads cached weights only. Qwen receives transcript sections through
Ollama on 127.0.0.1. Long transcripts are grouped into sections of up to 60
segments or 4,000 characters. Each section gets its own summary. Tasks must
match one segment, so assignments spanning segments may be missed. Timestamps
refer to speech segments and may be approximate. Check names, dates and
summaries against the recording. Speakers are not identified automatically.

## Tests

    python -m unittest test_media

For a manual check, record a short request with a name and deadline. Upload
both the original recording and a video containing the same audio. Compare
the downloaded transcript and JSON timestamps against playback.
