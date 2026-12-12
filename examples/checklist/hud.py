import streamlit as st

def draw():
    st.markdown("""<style>
    .stApp{background:radial-gradient(ellipse at 90% 0%,#142838,transparent 55%),linear-gradient(115deg,#080f18,#0b1019);color:#eef6ff}
    [data-testid=stHeader]{background:transparent;height:2rem}
    [data-testid=stToolbar]{display:none}
    .stMainBlockContainer{padding-top:2.4rem;max-width:1450px}
    [data-testid=stSidebar]{background:linear-gradient(165deg,#19131c,#09111a 45%);border-right:1px solid #714335}
    [data-testid=stSidebarUserContent]{padding-top:1.5rem}
    [data-testid=stCaptionContainer] p, [data-testid=stCaptionContainer]{color:#b8cfe0}
    h1,h2,h3{letter-spacing:-.035em;color:#f3f7ff}
    h1{font-size:2.1rem!important;padding-bottom:0!important}
    [data-testid=stVerticalBlockBorderWrapper], [data-testid=stVerticalBlock][style*="border:"]{border-color:#264958!important}
    [data-testid=stFileUploaderDropzone], [data-testid=stChatMessage]{background:#102331;border:1px solid #235164;border-radius:12px}
    [data-testid=stBottom]>div{background:#080f18}
    .stButton button,.stFormSubmitButton button{border:1px solid #437588;background:#112333;color:#bffaff;font-weight:600}
    button[kind=primary],.stFormSubmitButton button{background:linear-gradient(110deg,#912030,#be3834);border:1px solid #f37452;color:white}
    .stButton button:hover,.stFormSubmitButton button:hover{box-shadow:0 0 19px #22d3ee36;border-color:#63eafa;color:white}
    .armor{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:space-between;
    background:linear-gradient(100deg,#3c101a,#1e1722 40%,#092337);border:1px solid #784033;border-left:5px solid #e14c42;border-radius:14px;
    padding:18px 4%;min-height:134px}
    .armor:after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(110deg,transparent 0 19px,#fff1 20px,transparent 21px);mask-image:linear-gradient(90deg,transparent,#000)}
    .code,.ident{font:700 11px monospace;letter-spacing:.18em;color:#ffca75}
    .ident{border-bottom:1px solid #70362e;padding-bottom:15px;margin-bottom:12px}
    .brand{font:900 clamp(22px,3vw,40px) Arial;letter-spacing:.065em;color:#ffedcf;margin:5px 0}
    .status{font:600 11px monospace;letter-spacing:.11em;color:#7cedff}
    .reactor{width:107px;aspect-ratio:1;flex:none;display:grid;place-items:center;border-radius:50%;border:3px double #42ffff;
    background:repeating-conic-gradient(#9ff 0 12deg,#184354 12deg 20deg);box-shadow:0 0 28px #35dbff88,0 0 0 9px #112432,0 0 0 10px #519bb4}
    .reactor:before{content:"";width:77%;height:77%;border-radius:50%;background:radial-gradient(#fff 10%,#83faff 34%,#0d5869 39%,#081c2a 49%,#6af8ff 51%,#152c40 57%);box-shadow:0 0 9px #001}
    @media(max-width:650px){.reactor{width:58px}.status{font-size:9px}.armor{padding:15px}}
    </style>
<div class="armor"><div><div class="code">MK 01 &nbsp; / &nbsp; LOCAL AI</div>
<div class="brand">REVIEW DESK</div><div class="status">SOURCE INTELLIGENCE &nbsp; // &nbsp; QWEN + WHISPER</div></div>
<div class="reactor"></div></div>""",unsafe_allow_html=True)
    st.sidebar.markdown('<div class="ident">CONTROL PANEL &nbsp; // &nbsp; 01</div>',unsafe_allow_html=True)

paste_video=st.components.v2.component("paste_video",html="""<label>Watch YouTube automatically
<input type="url" placeholder="Paste a YouTube link to start" /></label><div></div>""",
css="""label{font:14px sans-serif;color:#9ae9f8}input{display:block;width:100%;box-sizing:border-box;
margin-top:8px;padding:13px;background:#0b1c2a;border:1px solid #337287;border-radius:9px;color:white;font:15px sans-serif}
input::placeholder{color:#a0b2c1}div{font:13px sans-serif;color:#ffbd83}""",
js="""export default function({parentElement:p,setTriggerValue}){
 const input=p.querySelector("input");
 function start(){
   try{
    const u=new URL(input.value.trim());
    if(u.protocol!=='https:'||!['youtu.be','youtube.com','m.youtube.com','www.youtube.com'].includes(u.hostname))throw Error();
    setTriggerValue('url',u.href);input.value='';p.querySelector("div").textContent="";
   }catch{p.querySelector("div").textContent="Paste a public HTTPS YouTube link."}
 }
 input.onpaste=()=>setTimeout(start,0);
 input.onkeydown=e=>{if(e.key==='Enter')start()};
}""")
