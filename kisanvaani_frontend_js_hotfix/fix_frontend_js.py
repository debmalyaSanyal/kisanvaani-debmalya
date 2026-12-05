from pathlib import Path

path = Path("frontend/index.html")
if not path.is_file():
    raise SystemExit("Run this script from the KisanVaani repository root; frontend/index.html was not found.")

html = path.read_text(encoding="utf-8")

# The previous patch accidentally wrote the two literal characters \ and n
# between the Speak handler and the Stop handler, invalidating the whole script.
bad = r'};\n$("stop").onclick='
good = '};\n$("stop").onclick='

if bad in html:
    html = html.replace(bad, good, 1)
elif r'\n$("stop").onclick=' in html:
    html = html.replace(r'\n$("stop").onclick=', '\n$("stop").onclick=', 1)
elif '\n$("stop").onclick=' in html:
    print("The JavaScript separator is already a real newline; no edit needed.")
else:
    raise SystemExit("Could not find the expected separator before the Stop button handler. No changes made.")

path.write_text(html, encoding="utf-8")
print("Fixed the JavaScript syntax error in frontend/index.html.")
print("Now refresh the browser with Ctrl+F5. If the server is running with --reload, it will reload automatically.")
