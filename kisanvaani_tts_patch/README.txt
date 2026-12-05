KisanVaani mixed Hindi/English speech patch

1. Extract the ZIP into your repository root (same level as backend/, frontend/, tests/).
2. Run in PowerShell:
   python .\\kisanvaani_tts_patch\\apply_tts_fix.py
3. Restart the server (Ctrl+C, then):
   python -m uvicorn backend.app.main:app --reload
4. Refresh http://127.0.0.1:8000 with Ctrl+F5, then press Speak answer.

This replaces frontend/index.html with a UTF-8 version and switches speech
segments: Devanagari text uses an installed Hindi voice; Latin text uses an
installed English voice. Stop audio cancels remaining segments.

Important: this does not translate the answer. Your device/browser must have
Hindi and English text-to-speech voices installed. If Hindi voice is missing,
the page reports that rather than silently skipping Hindi.
