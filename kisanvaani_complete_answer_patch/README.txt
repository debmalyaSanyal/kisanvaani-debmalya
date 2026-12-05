KisanVaani complete-answer + single-voice patch

Extract this folder into your repository root (same level as backend/, frontend/,
tests/ and requirements.txt).

Run in PowerShell from the repository root:
  python .\\kisanvaani_complete_answer_patch\\apply_complete_answer_fix.py
  python -m pytest -q

If tests pass, restart:
  Ctrl+C
  python -m uvicorn backend.app.main:app --reload

Refresh http://127.0.0.1:8000 with Ctrl+F5 and repeat the soybean question.

Changes:
- Removes the backend's 650-character answer slice. The complete selected
  retrieval chunk (currently bounded by the existing chunker) is returned.
- Uses one Hindi voice for the whole answer whenever Devanagari is present,
  including English technical words and numbers. No mid-answer voice switch.
- Stop audio cancels the utterance.

A Hindi speech voice must be installed/enabled in Windows. This patch does not
translate the answer. The knowledge PDF is synthetic training content, not
real agricultural advice. If the useful answer spans multiple retrieval chunks,
we will address that separately after this bounded fix is verified.

The script creates backups next to both changed files. Do not commit until the
full test suite passes and browser playback is checked.
