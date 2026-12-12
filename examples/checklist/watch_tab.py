import threading
import time
import streamlit as st
from autoplay import Watch


def stop_watch():
    job=st.session_state.pop("player_job",None)
    if job:
        job.cancel.set()


@st.fragment(run_every=4)
def monitor(job):
    if st.session_state.get("player_job") is not job:
        return
    job.last_seen=time.monotonic()
    with st.container(border=True):
        left,right=st.columns([2,3])
        with left:
            if job.image:
                st.image(job.image)
            else:
                st.caption("Waiting for the first frame...")
        with right:
            st.text(job.title)
            done="Stopped" if job.cancel.is_set() or job.failed else "Finished"
            status=done if job.done else ("Stopping" if job.cancel.is_set() else job.stage)
            st.progress(min(1.,job.seconds/max(1,job.duration)),text=f"{status}   /   {job.seconds:.0f} s of {job.duration:.0f} s")
            st.caption(f"{max(0,len(job.rows)-1)} observations. Speech times are approximate. Frames sampled about every 30 seconds. First 10 minutes only.")
            st.caption(f"Waiting for analysis  |  Speech segments {job.pending['Speech']}  |  Frames {job.pending['Frames']}")
            if len(job.rows)>1:
                st.text(job.rows[-1]["label"]+"  "+job.rows[-1]["text"][:140])
            if job.issue:
                st.warning(job.issue)
            if not job.done and st.button("Stop watching",key="stop_player"):
                job.cancel.set()
            if job.done and st.button("Watch again",key="retry_player"):
                stop_watch()
                st.rerun()
    if len(job.rows)>1 and not st.session_state.get("ready_video"):
        st.session_state.ready_video=True
        st.rerun()


def watch(url,whisper,key):
    job=st.session_state.get("player_job")
    if not job or job.url!=url:
        stop_watch()
        job=Watch(url,whisper)
        st.session_state.player_job=job
        st.session_state.ready_video=False
        threading.Thread(target=job.run,daemon=True).start()
    monitor(job)
    return job.rows.copy() if len(job.rows)>1 else []
