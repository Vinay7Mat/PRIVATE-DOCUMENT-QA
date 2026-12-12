"""Chat with selected sources. Source and conversation data are session-local."""
import hashlib
from pathlib import Path

import streamlit as st

from document_qa import answer
from knowledge import location, catalog, clean_title, search
from media import decode, transcribe, transcript
from video_notes import frames, describe


def add(sources, name, text):
    if not text.strip():
        raise ValueError("No readable text. Scanned PDFs need OCR first.")
    sid = hashlib.sha256((name + "\0" + text).encode()).hexdigest()
    sources[sid] = (name, text)


def video_text(data, suffix, whisper, model, visual):
    entries = []
    try:
        for segment in transcribe(decode(data, suffix), whisper(model)):
            entries.append((segment["start"], transcript([segment])))
    except Exception as exc:
        st.warning(f"Speech unavailable. {exc}")
    if visual:
        progress = st.empty()
        try:
            for t, image in frames(data, suffix, step=10):
                progress.info(f"Reading video at {t:.1f}s")
                entries.append((t, f"[Frame {t:.1f}s] " + describe(image)))
        except Exception as exc:
            st.warning(f"Visual analysis incomplete. {exc}")
        progress.empty()
    if not entries:
        raise ValueError("No evidence extracted. Try Link Agent for frame controls.")
    return "\n".join(s for _, s in sorted(entries))


def respond(sources, question, history):
    # Keep source boundaries and translate global line references back to each input.
    parts, spans = [], []
    count = 0
    for name, text in sources:
        lines = text.splitlines()
        spans.append((count, count + len(lines), name))
        count += len(lines)
        parts.extend(lines)
    previous = history[-1][0] if history else ""
    reply, evidence = answer("\n".join(parts), question, previous=previous, spans=spans)
    citations = []
    for number, line in evidence:
        start, _, title = next(s for s in spans if s[0] < number <= s[1])
        citations.append(f"[{number}] {title} / line {number - start}\n{line}")
    return reply, citations


def message(turn):
    question, reply, citations = turn
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        st.text(reply)
        if citations:
            with st.expander(f"Check sources ({len(citations)} lines)", expanded="could not answer" in reply):
                for reference in citations:
                    st.text(reference)


def chat(document, whisper):
    state = st.session_state
    sources = state.setdefault("chat_sources", {})
    state.setdefault("upload_version", 0)
    st.title("Ask your sources")
    st.caption("Add documents or a link below. Ask questions directly, without generating notes.")
    with st.container(border=True):
        left, right = st.columns(2)
        with left:
            uploads = st.file_uploader("Upload documents", type=["pdf", "docx", "txt", "log"],
                                       accept_multiple_files=True, max_upload_size=10,
                                       key=f"docs_{state.upload_version}")
            for upload in uploads:
                if upload.file_id in state.setdefault("processed_files", set()):
                    continue
                try:
                    text = document(upload.getvalue(), Path(upload.name).suffix.lower()[1:])
                    add(sources, upload.name, text)
                    state.processed_files.add(upload.file_id)
                except Exception as exc:
                    st.error(f"Could not read {upload.name}. {exc}")
        with right:
            from hud import paste_video
            pasted = paste_video(key="quick_yt",on_url_change=lambda:None).url
            with st.form("source_link", clear_on_submit=True):
                url = st.text_input("Paste a public link", placeholder="https://github.com/owner/project")
                submit = st.form_submit_button("Add link")
            st.caption("Use Add link for webpages, GitHub and direct video files.")
            if pasted:
                url,submit=pasted,True
            if submit and url.strip():
                try:
                    from link_source import source
                    with st.spinner("Reading the source..."):
                        kind, data, label = source(url.strip())
                        if kind == "youtube":
                            state.watch_url = label
                        elif kind == "text":
                            text = data
                        else:
                            text = video_text(data, kind, whisper, state.get("chat_whisper", "turbo"),
                                              state.get("chat_visual", True))
                        if kind != "youtube":
                            add(sources, clean_title(url.strip()), text)
                except Exception as exc:
                    st.error(f"Unable to open link ({type(exc).__name__}). Check access or upload a copy.")
    if state.get("watch_url"):
        from watch_tab import watch
        video_url = state.watch_url
        captured = watch(video_url, whisper, "assistant_" + video_url)
        if captured:
            sources["yt_"+video_url] = (video_url, "\n".join(r["label"] + " " + r["text"] for r in captured))
        if st.button("Close player and keep notes"):
            from watch_tab import stop_watch
            stop_watch()
            state.pop("watch_url", None)
            st.rerun()
    with st.sidebar:
        st.subheader("Chat sources")
        if sources:
            st.caption("Uncheck a source to exclude it. New selections start a fresh conversation.")
        active = [sid for sid, (name, _) in sources.items() if st.checkbox(name, value=True, key="src_" + sid)]
        with st.expander("Add saved knowledge"):
            saved = catalog() if location().is_file() else []
            if saved:
                lookup = {row["id"]: row for row in saved}
                choice = st.selectbox("Saved source", list(lookup), format_func=lambda i: lookup[i]["title"])
                if st.button("Add to chat"):
                    hits = search(ids=[choice], limit=lookup[choice]["total"])
                    add(sources, lookup[choice]["title"], "\n".join(r["label"] + " / " + r["text"] for r in hits))
                    st.rerun()
            else:
                st.caption("No saved sources yet.")
        with st.expander("Other video links"):
            st.selectbox("Installed Whisper model", ["turbo", "base", "small", "tiny"], key="chat_whisper")
            st.checkbox("Describe a frame every 10 seconds", value=True, key="chat_visual")
            st.caption("For closer inspection or local video files, use Link Agent.")
        if st.button("Clear chat and sources", disabled=not sources and not state.get("watch_url")):
            from watch_tab import stop_watch
            stop_watch()
            state.pop("watch_url", None)
            state.upload_version += 1
            state.chat_sources = {}
            state.processed_files = set()
            state.conversation = []
            st.rerun()
        st.caption("Clearing chat leaves your Library unchanged. Links contact the publisher. Answers use local Qwen.")
    if state.get("active_sources") != active:
        state.active_sources = active
        state.conversation = []
    if not active:
        if state.get("watch_url"):
            return
        st.info("Upload a PDF, Word or text file, add a link, or choose a saved source in the sidebar.")
        return
    st.caption("Using " + " | ".join(sources[i][0] for i in active))
    if not state.conversation:
        st.write("Ask about the video so far, or request a summary with timestamps." if state.get("watch_url") else "Try asking what someone does now, which skills are listed, or how two sources compare.")
    for turn in state.conversation:
        message(turn)
    question = st.chat_input("Ask a question about your sources", max_chars=500)
    if question and question.strip():
        with st.spinner("Checking your sources..."):
            result = respond([sources[i] for i in active], question.strip(), state.conversation)
        turn = (question, *result)
        state.conversation.append(turn)
        message(turn)
