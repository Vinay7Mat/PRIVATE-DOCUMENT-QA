from playwright.sync_api import sync_playwright
def browser(p):
    return p.chromium.launch(channel="msedge",headless=True,args=["--autoplay-policy=no-user-gesture-required","--mute-audio","--disk-cache-size=1"])

import base64
import re
import time
import threading
from queue import Queue, Empty
from media import transcribe
from video_notes import describe

START = """async () => {
 const v=document.querySelector('#movie_player video');
 const audio=new AudioContext({sampleRate:16000});
 const stream=v.captureStream();
 const chunks=[];
 if(stream.getAudioTracks().length){
   const src=audio.createMediaStreamSource(stream);
   const node=audio.createScriptProcessor(4096,1,1);
   node.onaudioprocess=e=>{
     if(v.closest('.ad-showing')||v.paused||chunks.length>=240)return;
     const x=e.inputBuffer.getChannelData(0),a=new Int16Array(x.length);
     for(let i=0;i<x.length;i++)a[i]=Math.max(-32768,Math.min(32767,x[i]*32767));
     chunks.push(btoa(String.fromCharCode(...new Uint8Array(a.buffer))));
   };
   src.connect(node);node.connect(audio.destination);
   window.reviewNodes=[src,node,audio];
   await audio.resume();
 }
 v.playbackRate=1.5;
 v.play().catch(()=>{});
 window.readPlayback=()=>{
   if(v.closest('.ad-showing'))return null;
   const c=document.createElement('canvas');c.width=576;c.height=Math.round(576*v.videoHeight/v.videoWidth);
   c.getContext('2d').drawImage(v,0,0,c.width,c.height);
   return [v.currentTime,v.ended,chunks.splice(0),c.toDataURL('image/jpeg',0.75).split(',')[1]];
 };
 return [v.currentTime,v.duration,document.title];
}"""


class Watch:
    def __init__(self,url,whisper):
        if not re.fullmatch(r"https://www\.youtube\.com/watch\?v=[a-zA-Z0-9_-]{11}",url):
            raise ValueError("Choose one public YouTube video.")
        self.url=url
        self.whisper=whisper
        self.rows=[]
        self.last_seen=time.monotonic()
        self.title="Opening public YouTube player"
        self.seconds=0
        self.duration=0
        self.image=None
        self.issue=""
        self.done=False
        self.cancel=threading.Event()

        self.pending={"Speech":0,"Frames":0}
        self.queues={k:Queue() for k in self.pending}
        self.captured=threading.Event()
        self.stage="Connecting"
        self.failed=False

    def analyze(self,kind):
        import numpy as np
        q=self.queues[kind]
        while not self.cancel.is_set():
            try:
                start,pos,data=q.get(timeout=0.5)
            except Empty:
                if self.captured.is_set() and q.empty():
                    return
                continue
            try:
                if kind=="Frames":
                    text=describe(data)
                    self.rows.append(dict(time=pos,label=f"Frame {pos:.0f}s",text=text))
                elif not data:
                    self.issue="No audio track for this segment."
                else:
                    samples=np.frombuffer(data,dtype="<i2").astype("float32")/32768
                    if abs(samples).max()<0.0001:
                        continue
                    for seg in transcribe(samples,self.whisper("tiny")):
                        stamp=min(pos,start+seg["start"]*1.5)
                        self.rows.append(dict(time=stamp,label=f"Speech ~{stamp:.0f}s",text=seg["text"]))
            except Exception as exc:
                if "No speech detected" not in str(exc):
                    self.issue=f"{kind} incomplete at {pos:.0f}s. {str(exc)[:120]}"
            finally:
                self.pending[kind]-=1

    def run(self):
        workers=[threading.Thread(target=self.analyze,args=(k,),daemon=True) for k in self.pending]
        for worker in workers:
            worker.start()
        try:
            with sync_playwright() as p:
                b=browser(p)
                t=b.new_page(accept_downloads=False)
                t.goto(self.url,wait_until="domcontentloaded")
                t.wait_for_function("""()=>{const v=document.querySelector('#movie_player video');
                if(!v||v.closest('.ad-showing'))return false;
                if(v.paused)v.play().catch(()=>{});
                return v.readyState>=2 && v.videoWidth>0 && v.currentTime>0}""",timeout=60000)
                start,duration,self.title=t.evaluate(START)
                if not 0<duration<86400:
                    raise ValueError("Live playback is unsupported.")
                self.duration=min(duration,600)
                self.rows.append(dict(time=0,label="YouTube title",text=self.title))
                self.stage="Playing"
                moved=time.monotonic()
                previous=-1
                retries=0
                deadline=time.monotonic()+1100
                while not self.cancel.is_set() and time.monotonic()<deadline:
                    if time.monotonic()-self.last_seen>180:
                        self.cancel.set()
                        break
                    t.wait_for_timeout(900)
                    cur=t.evaluate("""()=>{const v=document.querySelector('#movie_player video');
                    if(v.paused&&!v.ended)v.play().catch(()=>{});
                    if(v.closest('.ad-showing'))return null;
                    return [v.currentTime,v.ended]}""")
                    if cur and cur[0]>previous+0.1:
                        previous=cur[0]
                        moved=time.monotonic()
                    delay=time.monotonic()-moved
                    self.stage="Buffering" if delay>7 else "Playing"
                    if (not cur and delay>90) or (cur and (delay>14 or (cur[0]+5<previous and delay>4))):
                        if retries>=3:
                            raise RuntimeError("YouTube stopped responding after three retries. Use the notes below.")
                        retries+=1
                        self.stage=f"Reconnecting at {int(start)}s (attempt {retries})"
                        t.close()
                        t=b.new_page(accept_downloads=False)
                        t.goto(self.url+f"&t={int(start)}s",wait_until="domcontentloaded")
                        t.wait_for_function("""()=>{const v=document.querySelector('#movie_player video');
                            if(!v||v.closest('.ad-showing'))return false;
                            if(v.paused)v.play().catch(()=>{});
                            return v.readyState>=2 && v.videoWidth>0}""",timeout=35000)
                        t.evaluate("""pos=>{const v=document.querySelector('#movie_player video');
                            if(Math.abs(v.currentTime-pos)>1)v.currentTime=pos}""",start)
                        t.wait_for_function("""pos=>{const v=document.querySelector('#movie_player video');
                            return !v.seeking && v.readyState>=2 && v.currentTime>=pos-1}""",arg=start,timeout=20000)
                        t.evaluate(START)
                        previous=start
                        moved=time.monotonic()
                        continue
                    if not cur:
                        continue
                    self.seconds=max(self.seconds,cur[0])
                    if not cur[1] and cur[0]<min(start+(12 if not self.image else 30),self.duration):
                        continue
                    data=t.evaluate("()=>window.readPlayback()")
                    if not data:
                        continue
                    pos,ended,chunks,raw=data
                    self.image=base64.b64decode(raw)
                    audio=b"".join(base64.b64decode(c) for c in chunks)
                    for kind,content in (("Speech",audio),("Frames",self.image)):
                        self.pending[kind]+=1
                        self.queues[kind].put((start,pos,content))
                    if ended or pos>=self.duration-0.1:
                        break
                    retries=0
                    start=pos
                else:
                    if not self.cancel.is_set():
                        self.failed=True
                        self.issue="Playback timed out. Only part of the video was reviewed."
                b.close()
        except Exception as e:
            self.failed=True
            self.issue="YouTube did not resume. Try Watch again. Earlier observations are still available." if "Timeout" in str(e) else "Automatic playback stopped. "+str(e).splitlines()[0][:160]
        finally:
            self.captured.set()
            self.stage="Finishing analysis"
            deadline=time.monotonic()+300
            while any(w.is_alive() for w in workers) and not self.cancel.wait(0.5):
                if time.monotonic()>deadline or time.monotonic()-self.last_seen>180:
                    self.issue="Analysis stopped early. Available notes are ready."
                    self.cancel.set()
            self.done=True
