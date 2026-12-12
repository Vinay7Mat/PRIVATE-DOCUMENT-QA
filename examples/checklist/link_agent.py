"""Link Agent view, imported only when selected."""
import hashlib
import json
from pathlib import Path

import streamlit as st

from link_source import source
from media import decode, transcribe
from video_notes import answer, describe, frames, passages


def review(whisper):
    st.title("Link Agent")
    st.write("Explore public pages, GitHub sources and video. Ask a question and inspect the evidence.")
    url = st.text_input("Public HTTPS link", placeholder="YouTube, GitHub, an article or a direct video URL")
    upload = st.file_uploader("Or choose a video you can use", type=["mp4", "mov", "webm", "mkv"],
                              max_upload_size=100)
    st.caption("Use content you have permission to process. Links contact the publisher. "
               "Video analysis uses local models. Changing sources clears the session notes.")
    key = hashlib.sha256(upload.getbuffer()).hexdigest() if upload else url.strip()
    state = st.session_state
    if state.get("link_notes", {}).get("key") != key:
        state.link_notes = {"key": key}
    book = state.link_notes
    if st.button("Open source", disabled=not key, type="primary"):
        try:
            with st.spinner("Opening source..."):
                if upload:
                    kind, data, label = Path(upload.name).suffix[1:].lower(), upload.getvalue(), upload.name
                else:
                    kind, data, label = source(key)
                book.clear()
                book.update(key=key, kind=kind, label=label, data=data, pictures={}, speech=[])
                if kind == "text":
                    book["page"] = passages(data)
        except Exception as exc:
            st.error(f"Could not open this source ({type(exc).__name__}). Check public access. "
                     "For a blocked video, upload an authorized local copy.")
    if "kind" not in book:
        return
    st.text(book["label"])
    if book["kind"] == "youtube":
        from watch_tab import watch
        captured = watch(book["label"], whisper, "agent_" + book["label"])
        if captured:
            book["page"] = captured
        rows = book.get("page", [])
        if rows:
            st.success(f"{len(rows)} lines available from automatic playback.")
    elif book["kind"] == "text":
        rows = book["page"]
        st.caption(f"{len(rows)} searchable passages. GitHub repository links read the README only.")
    else:
        kind, data = book["kind"], book["data"]
        st.video(data, format={"mp4": "video/mp4", "mov": "video/quicktime",
                               "mkv": "video/x-matroska", "webm": "video/webm"}[kind])
        st.subheader("Review the footage")
        st.caption("Select a window in seconds. Sampling can miss actions between frames. "
                   "Every frame mode covers up to two seconds. Maximum 120 frames per run.")
        a, b, c = st.columns(3)
        start = a.number_input("From", 0, 599, 0)
        end = b.number_input("Until", 1, 600, 600)
        step = c.selectbox("Interval", [10, 5, 2, 1, 0.5, 0],
                           format_func=lambda x: f"{x} seconds" if x else "Every frame")
        model = st.selectbox("Installed Whisper model", ["turbo", "base", "small", "tiny"])
        mode = st.radio("Analyze", ["Frames and speech", "Frames only", "Speech only"], horizontal=True)
        if st.button("Analyze video", type="primary"):
            book.pop("reply", None)
            if mode != "Speech only":
                progress = st.empty()
                try:
                    for t, image in frames(data, kind, start, end, step):
                        if t in book["pictures"]:
                            continue
                        progress.info(f"Reading frame at {t:.3f}s...")
                        note = describe(image)
                        book["pictures"][t] = dict(time=t, label=f"Frame {t:.3f}s", text=note, image=image)
                except Exception as exc:
                    st.warning(f"Visual analysis incomplete. {exc}")
                finally:
                    progress.empty()
            if mode != "Frames only":
                try:
                    with st.spinner("Transcribing the full audio track..."):
                        segments = transcribe(decode(data, kind), whisper(model))
                        book["speech"] = [dict(time=s["start"], label=f"Speech {s['start']}-{s['end']}s",
                                               text=s["text"]) for s in segments]
                except Exception as exc:
                    st.warning(f"Speech unavailable. {exc}")
        rows = sorted([*book["pictures"].values(), *book["speech"]], key=lambda r: r["time"])
        st.caption(f"{len(book['pictures'])} frames analyzed and {len(book['speech'])} speech segments. "
                   "Visual descriptions may misread text. Music and other sounds are not classified.")
    if not rows:
        return
    from library_view import save_control

    save_control(book["label"], "Website" if book["kind"] == "text" else "Video", book["data"], rows)
    st.subheader("Ask this source")
    st.caption("Answers use up to six retrieved passages. Verify claims below. Only explicitly saved evidence persists.")
    with st.form("ask_source"):
        question = st.text_input("Question", max_chars=500)
        if st.form_submit_button("Ask locally") and question.strip():
            book.pop("reply", None)
            try:
                book["reply"] = answer(rows, question)
            except Exception as exc:
                st.error(str(exc))
    if book.get("reply"):
        reply, refs = book["reply"]
        st.text(reply)
        with st.expander("Retrieved evidence", expanded=True):
            for n, row in refs:
                st.text(f"[{n}] {row['label']}  {row['text']}")
                if "image" in row:
                    st.image(row["image"], width=400)
    clean = [{k: v for k, v in row.items() if k != "image"} for row in rows]
    st.download_button("Download evidence", json.dumps(clean, indent=2), "evidence.json", "application/json")
    search = st.text_input("Filter evidence").casefold()
    matches = [(n, row) for n, row in enumerate(rows, 1) if search in row["text"].casefold()]
    offset = st.selectbox("Evidence page", range(0, max(len(matches), 1), 10),
                          format_func=lambda i: str(i // 10 + 1))
    for n, row in matches[offset:offset + 10]:
        with st.container(border=True):
            st.caption(f"[{n}] {row['label']}")
            if "image" in row:
                st.image(row["image"], width=500)
            st.text(row["text"])
