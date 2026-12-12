"""Run with streamlit run recording_app.py --server.address 127.0.0.1."""

import hashlib
import json

import streamlit as st

from media import FORMATS, analyze, decode, stamp, transcribe, transcript


@st.cache_resource
def whisper(name):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True)


st.set_page_config(page_title="Recording notes", page_icon=":material/graphic_eq:")
st.caption("PRIVATE DOCUMENT QA  /  RECORDINGS")
st.title("Recording notes")
st.write("Turn spoken requests into a checklist. Review the transcript before generating notes.")
model = st.selectbox("Installed Whisper model", ["base", "turbo", "small", "tiny"])
upload = st.file_uploader("Choose audio or video", type=list(FORMATS), max_upload_size=100,
                          help="Up to 10 minutes of audio. Video frames are ignored.")
state = st.session_state
if upload is None:
    state.pop("recording", None)
    st.stop()

data = upload.getvalue()
suffix = upload.name.rsplit(".", 1)[-1].lower()
key = (hashlib.sha256(data).hexdigest(), suffix, model)
if state.get("recording", {}).get("key") != key:
    state.recording = {"key": key}
record = state.recording

if st.button("Transcribe locally", type="primary", icon=":material/graphic_eq:"):
    try:
        with st.spinner("Listening with Whisper..."):
            audio = decode(data, suffix)
            record["rows"] = transcribe(audio, whisper(model))
            record.pop("report", None)
    except Exception as exc:
        st.error(f"Transcription failed. Check the selected model and recording. {exc}")
if "rows" not in record:
    st.stop()

rows = record["rows"]
plain = transcript(rows)
st.subheader("Transcript")
st.code(plain, language=None, wrap_lines=True, height=240)
st.download_button("Download transcript", plain, "transcript.txt", "text/plain")
st.caption("Qwen runs through local Ollama. Verify names, dates and suggested tasks against the recording.")
if st.button("Generate summary and tasks", type="primary"):
    try:
        with st.spinner("Reading the transcript with Qwen..."):
            record["report"] = analyze(rows)
    except Exception as exc:
        st.error(f"Could not generate notes. Check Ollama and qwen3.5:0.8b. {exc}")
if "report" in record:
    report = record["report"]
    st.subheader("Summary")
    for section in report["summaries"]:
        st.text(f"{stamp(section['start'])}   {section['text']}")
    st.subheader(f"Suggested tasks ({len(report['items'])})")
    for item in report["items"]:
        with st.container(border=True):
            st.text(f"{stamp(item['start'])}   {item['action']}")
            st.text(f"Owner: {item['owner'] or 'Unknown'}   |   Due: {item['deadline'] or 'Unknown'}")
            st.text(item["source"])
    st.caption(f"Skipped {report['skipped']} unsupported suggestions.")
    st.download_button("Download notes and transcript", json.dumps(report, indent=2),
                       "recording.json", "application/json")
