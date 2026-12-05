from pathlib import Path
import shutil

ROOT = Path.cwd()
FRONTEND = ROOT / "frontend" / "index.html"
RETRIEVAL = ROOT / "backend" / "app" / "agents" / "retrieval.py"

for path in (FRONTEND, RETRIEVAL):
    if not path.is_file():
        raise SystemExit(f"Missing {path.relative_to(ROOT)}. Run this script from repository root.")

html = FRONTEND.read_text(encoding="utf-8")
retrieval = RETRIEVAL.read_text(encoding="utf-8")

old_excerpt = '"excerpt": doc["text"][:650]'
new_excerpt = '"excerpt": doc["text"]'
if old_excerpt in retrieval:
    retrieval = retrieval.replace(old_excerpt, new_excerpt, 1)
elif new_excerpt not in retrieval:
    raise SystemExit("Expected retrieval excerpt line was not found. No files changed.")

start = html.find('$("speak").onclick=')
stop = html.find('$("stop").onclick=', start)
if start < 0 or stop < 0:
    raise SystemExit("Could not locate Speak answer and Stop audio handlers. No files changed.")

handler = '$("speak").onclick=async()=>{\n  if(!latestAnswer||!window.speechSynthesis){\n    $("status").textContent="Speech output is unavailable.";\n    return;\n  }\n  const runId=(window.__kvSpeechRunId||0)+1;\n  window.__kvSpeechRunId=runId;\n  speechSynthesis.cancel();\n\n  const voices=await new Promise(resolve=>{\n    const current=speechSynthesis.getVoices();\n    if(current.length)return resolve(current);\n    let done=false;\n    const finish=()=>{if(done)return;done=true;resolve(speechSynthesis.getVoices());};\n    speechSynthesis.addEventListener?.("voiceschanged",finish,{once:true});\n    setTimeout(finish,1500);\n  });\n  if(runId!==window.__kvSpeechRunId)return;\n\n  // One Hindi voice reads the complete answer, including English technical terms.\n  const hasHindi=/[\\\\u0900-\\\\u097F]/u.test(latestAnswer);\n  const useHindi=hasHindi||$("language").value==="hi-IN";\n  const voice=useHindi\n    ? (voices.find(v=>v.lang.toLowerCase()==="hi-in")||voices.find(v=>v.lang.toLowerCase().startsWith("hi")))\n    : (voices.find(v=>v.lang.toLowerCase()==="en-in")||voices.find(v=>v.lang.toLowerCase().startsWith("en")));\n  if(useHindi&&!voice){\n    $("status").textContent="No Hindi voice is installed or enabled. Enable a Hindi text-to-speech voice in Windows, then reload.";\n    return;\n  }\n  if(!voice){\n    $("status").textContent="No suitable speech voice is available on this device.";\n    return;\n  }\n  const utterance=new SpeechSynthesisUtterance(latestAnswer);\n  utterance.lang=voice.lang;\n  utterance.voice=voice;\n  utterance.rate=0.88;\n  utterance.onstart=()=>$("status").textContent="Speaking the complete answer…";\n  utterance.onend=()=>{if(runId===window.__kvSpeechRunId)$("status").textContent="Finished speaking.";};\n  utterance.onerror=e=>{if(runId===window.__kvSpeechRunId)$("status").textContent="Speech playback stopped: "+e.error;};\n  speechSynthesis.speak(utterance);\n};\n'
html = html[:start] + handler + "\\n" + html[stop:]

stop_start = html.find('$("stop").onclick=')
stop_end = html.find(";", stop_start)
if stop_start >= 0 and stop_end >= 0:
    stop_handler = html[stop_start:stop_end+1]
    if "__kvSpeechRunId" not in stop_handler and "speechSynthesis.cancel();" in stop_handler:
        updated = stop_handler.replace(
            "speechSynthesis.cancel();",
            "window.__kvSpeechRunId=(window.__kvSpeechRunId||0)+1;speechSynthesis.cancel();",
            1
        )
        html = html[:stop_start] + updated + html[stop_end+1:]

for path in (FRONTEND, RETRIEVAL):
    backup = path.with_name(path.name + ".before_complete_answer_fix")
    if not backup.exists():
        shutil.copy2(path, backup)

RETRIEVAL.write_text(retrieval, encoding="utf-8")
FRONTEND.write_text(html, encoding="utf-8")
print("Backend now returns the full selected retrieval chunk (instead of slicing at 650 characters).")
print("Frontend now uses one Hindi voice for the entire Hindi/mixed-script answer.")
print("Backups saved beside the modified files.")
print("Run: python -m pytest -q")
