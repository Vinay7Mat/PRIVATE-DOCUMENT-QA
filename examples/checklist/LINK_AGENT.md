# Link Agent

From examples/checklist install the dashboard dependencies and link readers.

    python -m pip install -r requirements.txt -r requirements-media.txt -r requirements-links.txt
    ollama pull qwen3.5:0.8b
    python -m streamlit run dashboard.py --server.address 127.0.0.1 --browser.gatherUsageStats false

Follow RECORDINGS.md for the optional Whisper model download. Choose Link Agent
from Workspace. Paste one public HTTPS URL or upload a local video you have
permission to process. Click Open source.

- Public HTML and text are read without executing scripts. Repository links read
  the GitHub README. Use a GitHub blob link for a specific text file.
- YouTube support requires an accessible combined HTTPS MP4 stream. If the host
  requires a login, blocks downloads or lacks that format, use an authorized
  video file. No cookies or account sign-in are needed for the local app.
- For videos choose an interval and a frame spacing. Every frame mode processes
  up to two seconds per run. Shorter intervals help with slides and fast actions.
  Results accumulate across windows for the current source. Speech analysis
  always transcribes the full first audio track. No captions are required.
- Ask questions and compare answers with retrieved excerpts and frame previews.
  Download evidence saves text, descriptions and timestamps as JSON.

Use trusted sources on localhost only. Link requests go to external sites.
Model calls stay local. Sources stay in session until you choose Save to library.
See DASHBOARD.md for local storage details. Extracted text is capped at 3 MiB per response.
Video limits are 100 MiB, ten minutes and 120 frames per run. Longer clips
must be split before upload. Retrieval selects up to six passages by keyword
overlap. Descriptions and answers can omit details or invent citations.
Images are resized, speech may be inaccurate and music is not classified.
Review the actual source before relying on results.
