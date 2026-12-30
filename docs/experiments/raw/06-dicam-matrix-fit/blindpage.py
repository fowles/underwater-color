import sys,json,base64; S=sys.argv[1]; K=json.load(open(S+"/blind/key.json"))
b=lambda i,t:"data:image/webp;base64,"+base64.b64encode(open(f"{S}/blind/{i:02d}{t}.webp","rb").read()).decode()
pairs=[[b(i,"a"),b(i,"h")] if k["adaptive_left"] else [b(i,"h"),b(i,"a")] for i,k in enumerate(K)]
bits=0
for k in K: bits=bits<<2|k["adaptive_left"]<<1|(k["group"]=="open")
code=f"{bits^0x9d3a6c51e7:010x}"
open(S+"/which-looks-better.html","w").write("""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Which looks better?</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:#1b1b1b;color:#eee;font:16px/1.45 system-ui,sans-serif;height:100dvh;display:flex;flex-direction:column}
header{display:flex;gap:12px;align-items:center;padding:10px 14px}header h1{font-size:17px;margin:0;flex:1}
#pair{flex:1;min-height:0;display:flex;gap:8px;padding:0 8px}
#pair button{flex:1;min-width:0;min-height:0;padding:0;border:0;border-radius:4px;background:none;cursor:pointer;display:flex;align-items:center;justify-content:center}
#pair button.chosen{outline:3px solid #fff}
#pair img{max-width:100%;max-height:100%;display:block}
nav{display:flex;gap:8px;justify-content:center;padding:10px;flex-wrap:wrap}
nav button,#copy,#back,#again{font:inherit;color:#eee;background:#3a3a3a;border:1px solid #666;border-radius:6px;padding:10px 16px;cursor:pointer}
button:focus-visible{outline:3px solid #8bbcff}
#done{padding:24px;max-width:640px;margin:auto}textarea{width:100%;height:84px;font:15px ui-monospace,monospace;background:#111;color:#eee;border:1px solid #666;border-radius:6px;padding:10px;margin:10px 0}
@media(max-aspect-ratio:1/1){#pair{flex-direction:column}}
</style></head><body>
<header><h1 id="t">Which looks better?</h1><span id="n"></span><button id="back">Back</button></header>
<main id="pair"><button id="L"><img alt="First version"></button><button id="R"><img alt="Second version"></button></main>
<nav id="nav"><button id="l">← <span class="a">Left</span></button><button id="e">No preference (space)</button><button id="r"><span class="b">Right</span> →</button></nav>
<section id="done" hidden><h2>All done</h2><p>Copy this and paste it into the chat.</p><textarea id="out" readonly></textarea><button id="copy">Copy</button> <button id="again">Review my picks</button></section>
<script>
const P=__P__,CODE="__C__",KEY="blind-"+CODE,$=i=>document.getElementById(i);
let picks=[],at=0;try{const s=JSON.parse(localStorage.getItem(KEY));if(s&&Array.isArray(s.picks)){picks=s.picks;at=Math.min(s.at,P.length)}}catch(e){}
const tall=matchMedia("(max-aspect-ratio:1/1)");
function show(){try{localStorage.setItem(KEY,JSON.stringify({picks,at}))}catch(e){}
 const d=at>=P.length;$("pair").hidden=$("nav").hidden=d;$("done").hidden=!d;$("back").disabled=at==0;$("n").textContent=d?"":(at+1)+" of "+P.length;
 document.querySelector(".a").textContent=tall.matches?"Top":"Left";document.querySelector(".b").textContent=tall.matches?"Bottom":"Right";
 if(d){$("out").value="picks "+picks.join("")+" set "+CODE;return}
 $("L").firstChild.src=P[at][0];$("R").firstChild.src=P[at][1];$("L").classList.toggle("chosen",picks[at]=="L");$("R").classList.toggle("chosen",picks[at]=="R")}
function pick(v){if(at<P.length){picks[at]=v;at++;show()}}
function back(){if(at>0){at--;show()}}
$("L").onclick=$("l").onclick=()=>pick("L");$("R").onclick=$("r").onclick=()=>pick("R");$("e").onclick=()=>pick("=");$("back").onclick=back;$("again").onclick=()=>{at=0;show()};
$("copy").onclick=async()=>{const o=$("out");o.select();let ok=false;try{await navigator.clipboard.writeText(o.value);ok=true}catch(e){ok=document.execCommand("copy")}$("copy").textContent=ok?"Copied":"Select the text and copy it"};
addEventListener("keydown",e=>{if(e.repeat||e.metaKey||e.ctrlKey||e.altKey)return;const f={ArrowLeft:()=>pick("L"),ArrowRight:()=>pick("R")," ":()=>pick("="),Backspace:back}[e.key];if(f&&at<P.length){e.preventDefault();document.activeElement.blur();f()}});
tall.addEventListener("change",show);show();
</script></body></html>""".replace("__P__",json.dumps(pairs)).replace("__C__",code))
