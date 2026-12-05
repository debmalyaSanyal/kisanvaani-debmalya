KisanVaani frontend JavaScript hotfix

This fixes a typo in the previous complete-answer patch. That patch inserted
literal backslash+n characters before the Stop button handler, which caused a
JavaScript syntax error and prevented every button handler from running.

Extract this folder into the KisanVaani repository root, then run in PowerShell:

  python .\kisanvaani_frontend_js_hotfix\fix_frontend_js.py

Then refresh http://127.0.0.1:8000 using Ctrl+F5.
If the page is still open, also check the browser Console (F12) for errors.

No backend code or data is changed.
