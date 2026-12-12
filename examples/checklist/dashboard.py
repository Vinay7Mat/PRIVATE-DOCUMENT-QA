"""Unified local workspace for documents and recordings."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from checklist import DEMO, checklist, read_notice
from document_qa import answer
from document_notes import document_report, log_report, looks_like_log
from media import FORMATS, analyze, decode, stamp, summarize, transcribe, transcript


@st.cache_resource
def whisper(name):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True)


def document(data, suffix):
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("Choose a document up to 10 MiB.")
    with TemporaryDirectory() as folder:
        path = Path(folder) / ("source." + suffix)
        path.write_bytes(data)
        return path.read_text(encoding="utf-8-sig") if suffix == "log" else read_notice(path)


def change_status(index):
    task = st.session_state.workspace["report"]["items"][index]
    task["done"] = not task["done"]


def matches(query, *values):
    return any(query in str(value).casefold() for value in values if value is not None)


st.set_page_config(page_title="Local review desk", page_icon=":material/fact_check:", layout="wide")
from hud import draw
draw()
workspace = st.sidebar.selectbox("Workspace", ["Assistant", "Review desk", "Link Agent", "Library"])
if workspace == "Assistant":
    from assistant_view import chat

    chat(document, whisper)
    st.stop()
if workspace == "Library":
    from library_view import browse

    browse()
    st.stop()
if workspace == "Link Agent":
    from link_agent import review

    review(whisper)
    st.stop()

st.title("Review desk")
st.write("Find requests, check the evidence and track what you finish.")
with st.sidebar:
    st.header("Source")
    upload = st.file_uploader("Document, audio or video", type=["txt", "log", "pdf", "docx", *FORMATS],
                              max_upload_size=100, key="source")
    st.caption("Documents up to 10 MiB. Recordings up to 100 MiB and 10 minutes.")
    demo = upload is None and st.toggle("Use school fair example")
    if upload is not None:
        suffix = Path(upload.name).suffix.lower().lstrip(".")
        data = upload.getvalue()
        name = upload.name
    elif demo:
        suffix, data, name = "txt", DEMO.encode(), "School fair.txt"
    else:
        st.session_state.pop("workspace", None)
        st.info("Upload a file or try the example to begin.")
        st.stop()
    recording = suffix in FORMATS
    model = st.selectbox("Installed Whisper model", ["base", "turbo", "small", "tiny"]) if recording else None
    key = (name, hashlib.sha256(data).hexdigest(), model)
    if st.session_state.get("workspace", {}).get("key") != key:
        st.session_state.workspace = {"key": key}
        st.session_state.pop("search_text", None)
        st.session_state.pop("task_filter", None)
    work = st.session_state.workspace
    st.caption("Switching sources or models clears progress. Export first.")
    if recording and "rows" not in work:
        if st.button("Transcribe", type="primary"):
            try:
                with st.spinner("Transcribing speech..."):
                    audio = decode(data, suffix)
                    work["rows"] = transcribe(audio, whisper(model))
            except Exception as exc:
                st.error(f"Check the recording and installed model. {exc}")
    elif not recording and "text" not in work:
        try:
            work["text"] = document(data, suffix)
        except Exception as exc:
            st.error(f"Cannot open document. {exc}")
    if "rows" not in work and "text" not in work:
        st.stop()
    if "text" not in work:
        work["text"] = transcript(work["rows"])
    st.download_button("Download source text", work["text"], "source.txt", "text/plain")
    fast = False
    if not recording:
        fast = st.checkbox("Fast log scan", value=looks_like_log(name, work["text"]),
                           key="log_" + key[1], help="Count error and warning keywords locally without AI.")
        if work.get("fast") != fast:
            work.pop("report", None)
            work["fast"] = fast
        st.caption(f"{len(work['text'].splitlines()):,} lines. " +
                   ("Scans all lines locally." if fast else "Long documents run in sections. This can take time."))
    if "report" not in work and (work.pop("retry", False) or st.button("Generate notes", type="primary")):
        try:
            with st.spinner("Scanning log..." if fast else "Reading with local Qwen..."):
                if recording:
                    result = analyze(work["rows"])
                elif fast:
                    result = log_report(work["text"])
                else:
                    bar = st.progress(0)
                    def update(done, total):
                        bar.progress(done / total, text=f"Processed {done} of {total} sections")
                    result = document_report(work["text"], checklist, summarize, update,
                                             work.setdefault("parts", {}))
                    bar.empty()
                for task in result["items"]:
                    task["done"] = False
                work["report"] = result
        except Exception as exc:
            st.error(f"Could not generate notes. {exc}")
    if "report" in work:
        export = dict(work["report"], filename=name, source_text=work["text"])
        st.download_button("Export full checklist", json.dumps(export, indent=2),
                           "review.json", "application/json")

    from library_view import save_document

    save_document(name, data, work)

st.text(name)
st.subheader("Ask this document" if not recording else "Ask this transcript")
st.caption("Ask directly from the uploaded text. No need to generate notes or save to the library.")
with st.form("ask_" + key[1]):
    question = st.text_input("Your question", placeholder="What is the current role? What responsibilities are listed?",
                             max_chars=500, key="question_" + key[1])
    if st.form_submit_button("Ask", type="primary"):
        if question.strip():
            with st.spinner("Checking the source..."):
                work["answer"] = (question, *answer(work["text"], question.strip()))
        else:
            work.pop("answer", None)
            st.info("Type a question first.")
if "answer" in work:
    asked, reply, evidence = work["answer"]
    with st.container(border=True):
        st.caption("Answer to")
        st.text(asked)
        st.text(reply)
        with st.expander("Check source lines", expanded="could not answer" in reply):
            for line, passage in evidence:
                st.text(f"Line {line}: {passage}")
report = work.get("report")
if report and report.get("log"):
    a, b, c = st.columns(3)
    a.metric("Lines scanned", report["lines"])
    b.metric("Error keyword lines", report["errors"])
    c.metric("Warning keyword lines", report["warnings"])
    st.caption("Keyword matches are leads, not confirmed failures. Error matches take priority over warnings.")
    if report["tags"]:
        st.text("Frequent tags: " + "   ".join(f"{tag} ({n})" for tag, n in report["tags"]))
elif report:
    if report.get("failed"):
        st.warning(f"Partial results. {len(report['failed'])} operations failed.")
        st.text("\n".join(report["failed"][:5]))
        if st.button("Retry missing sections"):
            work.pop("report")
            work["retry"] = True
            st.rerun()
    tasks = report["items"]
    done = sum(item["done"] for item in tasks)
    for col, label, value in zip(st.columns(3), ["Open tasks", "Completed", "Missing deadline"],
                                 [len(tasks) - done, done, sum(not t["deadline"] for t in tasks)]):
        col.metric(label, value, border=True)
    if tasks:
        st.progress(done / len(tasks))
    st.caption(f"Skipped {report['skipped']} unsupported suggestions. Verify names and dates against the source.")
query = st.text_input("Filter by exact text", key="search_text", placeholder="Find a word or phrase in the source and notes").strip().casefold()
if query:
    st.caption("This filter looks for an exact phrase. Use the question box above for answers.")
if report and report.get("log"):
    st.subheader("First 100 keyword matches")
    st.caption("Search covers the entire source below. Clear Fast log scan to generate AI notes.")
    for hit in report["hits"]:
        if matches(query, hit["text"], hit["level"]):
            st.text(f"Line {hit['line']} | {hit['level']} | {hit['text']}")
elif report:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("Checklist")
        status = st.radio("Show", ["All", "Open", "Completed"], horizontal=True, key="task_filter")
        shown = 0
        for i, item in enumerate(tasks):
            if status != "All" and (status == "Completed") != item["done"]:
                continue
            if not matches(query, item["action"], item["owner"], item["deadline"], item["source"]):
                continue
            shown += 1
            with st.container(border=True):
                location = stamp(item["start"]) if recording else f"Line {item['line']}"
                st.text(item["action"])
                st.text(f"Owner: {item['owner'] or 'Unknown'}   |   Due: {item['deadline'] or 'Unknown'}")
                st.caption(location)
                st.text(item["source"])
                st.button("Reopen" if item["done"] else "Mark complete", key=f"task-{i}",
                          on_click=change_status, args=(i,))
        if not shown:
            st.info("No matching tasks." if tasks else "No action items found. You can still ask questions above.")
    with right:
        st.subheader("Summary")
        if not report["summaries"]:
            st.info("Summary unavailable. You can still ask the source directly.")
        elif not any(matches(query, p["text"]) for p in report["summaries"]):
            st.info("Clear the filter to see the summary.")
        for part in report["summaries"]:
            if matches(query, part["text"]):
                if recording:
                    st.caption(stamp(part["start"]))
                elif part.get("label"):
                    st.caption(part["label"])
                st.text(part["text"])
else:
    st.caption("Generate notes in the sidebar for an optional summary and task list.")
st.subheader("Source text")
lines = [f"{i:>3}  {line}" for i, line in enumerate(work["text"].splitlines(), 1) if matches(query, line)]
if lines:
    page = st.selectbox("Source page", range(1, (len(lines) + 499) // 500 + 1)) if len(lines) > 500 else 1
    st.code("\n".join(lines[(page-1)*500:page*500]), language=None, wrap_lines=True, height=320)
else:
    st.info("No exact phrase found. Clear the filter to see all lines or use Ask above.")
