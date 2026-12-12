# Review desk

Use a single local Streamlit dashboard for documents, audio and video.
Run these commands from examples/checklist in a Python 3.11 virtual environment.

    python -m pip install -r requirements.txt -r requirements-media.txt
    ollama pull qwen3.5:0.8b
    python -m streamlit run dashboard.py --server.address 127.0.0.1 --browser.gatherUsageStats false

Start Ollama for notes. For speech, follow [the Whisper setup](RECORDINGS.md)
once before choosing the matching model in the sidebar.

1. Try the school fair example or upload one trusted file. Select Transcribe
   for a recording. Inspect the source text before generating notes.
2. Select Generate notes. Search by phrase, owner or deadline. The status
   filter applies to tasks only. Counts always reflect the full checklist.
3. Mark tasks complete or reopen them. Export full checklist downloads JSON
   including the source, summaries and all tasks with their done flags,
   even when results are filtered. Source text is also available separately.

Progress is held only for the current source in the browser session. Export
before changing files, switching Whisper models or refreshing the page.
The export may contain private information. Store it accordingly.

Documents support UTF-8 TXT, text PDFs and DOCX up to 10 MiB, 60 extracted
lines and 4,000 characters. Scans need separate OCR. Recording support covers
MP3, WAV, M4A, FLAC, MP4, MOV, MKV and WebM up to 100 MiB and 10 minutes of
audio. Video frames are ignored. Review summaries and inferred assignments
against the original. Line numbers refer to extracted text and timestamps
are approximate.

Run the dashboard interaction tests with python -m unittest test_dashboard.
They use simulated model responses and require no model downloads.
