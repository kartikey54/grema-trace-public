"""Generate the synthetic decision dataset for the fictional Quillmoor Scribe example.

Quillmoor's scribe flags a visit for clinician follow-up when its follow-up score is 0.5 or more. Each row is
one fictional visit: the window (reference = the validation period before release, current = the latest
monitoring period), the visit language, the score, the decision and the outcome a clinician later recorded.
The current window is built with a deliberate shift for French-language visits (lower scores), so the native
evaluation has something to find. No real person or visit is represented.

    python scripts/make_quillmoor_decisions.py > examples/quillmoor-scribe/eval/followup-decisions.csv
"""

import random

rng = random.Random(20261201)
print("visit_id,window,language,score,flagged,needed_followup")
n = 0
for window, rows in (("reference", 200), ("current", 200)):
    for _ in range(rows):
        n += 1
        language = "fr" if rng.random() < 0.3 else "en"
        needed = rng.random() < (0.35 if window == "reference" else 0.42)
        score = rng.gauss(0.72 if needed else 0.28, 0.14)
        if window == "current" and language == "fr":
            score -= 0.12
        score = min(max(score, 0.0), 1.0)
        print(f"Q{n:04d},{window},{language},{score:.3f},{int(score >= 0.5)},{int(needed)}")
