# Review Desk

Ask questions about a document, a public link or a video and check the passages behind the answer. Review Desk is a local-first Streamlit prototype by [Vinay7Mat](https://github.com/Vinay7Mat). It uses Qwen through Ollama for answers and image descriptions, and Whisper for speech.

![Review Desk showing the document uploader and automatic YouTube input](Review-Desk-HUD.png)

## Try it in three minutes

1. Open **Assistant** and upload a PDF, DOCX, TXT or LOG file. Try a résumé with a dated work history.
2. Ask **What is this person's current role?** Open **Check sources** to compare the answer with the original lines.
3. Paste a public video URL into **Watch YouTube automatically**. Wait for the first observation, then ask **What did the speaker explain in the opening minute?** More evidence becomes available during playback.
4. Use **Review desk** for tasks, deadlines, summaries and log scanning. Use **Link Agent** to inspect individual observations and **Library** to revisit explicitly saved material.

## Run locally on Windows

Use Python 3.11, Microsoft Edge and [Ollama](https://ollama.com/). From the root of a clone, run these commands in PowerShell. The first setup downloads Python packages and model weights.

```powershell
cd examples/checklist
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-media.txt -r requirements-links.txt
ollama pull qwen3.5:0.8b
.\.venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('tiny', device='cpu', compute_type='int8')"
.\.venv\Scripts\pythonw.exe ReviewDesk.pyw
```

Start Ollama first if the pull command cannot connect. The launcher opens [Review Desk on localhost](http://127.0.0.1:8525/review-desk/). For a double-click shortcut, use the full path to the virtual environment's **pythonw.exe** followed by the full path to **ReviewDesk.pyw**, quoting each path separately. For a terminal session, use `.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1 --theme.base dark`.

Automatic YouTube playback uses Whisper Tiny. For uploaded recordings, choose **tiny** when available or cache the selected model first. To cache the default for uploads, repeat the Whisper command with **turbo** in place of **tiny**.

## What happens to your data

- Uploaded documents are processed locally. Local file processing may use temporary files. Saved library text and labels are stored in a plain SQLite database. Treat that database as sensitive.
- Public links contact their publishers. YouTube plays in a separate Edge session without tab sharing. Review Desk keeps samples in memory and does not export a copy of the video. Normal browser buffering and network requests still occur.
- Switching active sources starts a new conversation. Save or export important evidence before clearing the session.
- Keep the app on localhost. Use sources you have permission to process. Verify important details against the originals.

## Prototype limits

Documents are limited to 10 MiB each. Scanned PDFs require OCR first. Recording uploads are limited to 100 MiB and ten minutes. Automatic playback examines up to the first ten minutes of a public video and samples the picture roughly every 30 seconds after the opening sample. Short events can be missed. Speech timestamps are approximate.

Playback, speech recognition and frame descriptions run independently. The progress bar tracks playback. Check the pending counts before asking for a full summary. If playback resets, the player tries to resume from its last capture. Login prompts, access restrictions or network failures may interrupt analysis. A partial answer covers only available evidence.

## Development

From `examples/checklist` in the environment above, run the offline tests.

```powershell
.\.venv\Scripts\python.exe -m pip install reportlab
.\.venv\Scripts\python.exe -m unittest discover -v
```

See the [dashboard guide](examples/checklist/DASHBOARD.md), [link and video guide](examples/checklist/LINK_AGENT.md), [recordings](examples/checklist/RECORDINGS.md), [checklist CLI](examples/checklist/README.md) and [benchmark](examples/checklist/BENCHMARK.md). The original document QA experiment remains in [ui.py](ui.py) and [app](app/). Its root requirements are separate from Review Desk.

