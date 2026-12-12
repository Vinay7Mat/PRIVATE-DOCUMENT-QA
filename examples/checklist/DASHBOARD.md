# Review Desk workspace guide

Start in **Assistant** for questions about multiple sources. Choose **Review desk** for checklist tools. [Current setup and demo](../../README.md).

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

Documents support UTF-8 TXT and LOG files, text PDFs and DOCX up to 10 MiB. Scans need separate OCR. Recording support covers
MP3, WAV, M4A, FLAC, MP4, MOV, MKV and WebM up to 100 MiB and 10 minutes of
audio. Video frames are ignored. Review summaries and inferred assignments
against the original. Line numbers refer to extracted text and timestamps
are approximate.

Run the dashboard interaction tests with python -m unittest test_dashboard.
They use simulated model responses and require no model downloads.

## Large documents and logs

The dashboard processes AI notes in sections of up to 60 lines and 4,000
characters each. A longer line is split into fragments with the same source
line number. Summaries cover individual sections. Check the original for
details spanning a boundary. Retry missing sections reuses successful model
responses in the current session. Export any task edits before retrying.

Fast log scan is selected automatically for .log files, filenames containing
the word log or logs, and common telemetry text. It scans every line locally
without model calls. Error keywords take precedence over warnings on the
same line. Counts are keyword matches and can include false positives.
The preview shows the first 100 matching lines, clipped to 500 characters
each. Search the full source below the preview in pages of 500 lines.
Clear Fast log scan before generating notes for AI summaries and tasks.

## Persistent library

Choose Save to library after extracting a document, transcribing a recording
or analyzing a source in Link Agent. Switch Workspace to Library. Search
keywords offline, filter sources or ask local Qwen a question. Check the
numbered passages before trusting the answer. Retrieval uses SQLite FTS5
keyword search with up to six excerpts and favors different matching sources.
No embedding service or training is required.

The local SQLite database contains extracted text, frame descriptions,
timestamps and source labels. It does not store raw videos, image bytes,
chat history or task completion flags. Query strings and URL fragments are
removed from saved source labels. Saving identical content under the same
name and type avoids duplicates. New content creates a separate version.
Saving another window from the same video adds its frame evidence.

Windows stores the unencrypted file under %LOCALAPPDATA%\ReviewDesk\library.sqlite3.
Set REVIEW_DESK_DB to choose a different location before starting the server.
Keep the app on localhost. All sessions on the same server share the library.
Use Manage saved sources to remove a source. This is not secure erasure.

## Windows app window

With the dependencies installed, run ReviewDesk.pyw using pythonw.exe from
the same environment. For a shortcut set its target to pythonw.exe followed
by the quoted full path of ReviewDesk.pyw. The launcher starts Streamlit at
http://127.0.0.1:8525/review-desk/ and starts local Ollama if installed and
offline. It opens Edge in app mode, with Chrome or browser fallback.
Closing the window leaves the local services running for reuse until sign-out.
No startup task is installed. See %LOCALAPPDATA%\ReviewDesk\startup.log for
server startup errors.
