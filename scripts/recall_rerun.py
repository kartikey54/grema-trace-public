"""Score a re-run of the November 2026 recall evaluation (docs/recall-eval-2026-11.md).

Input: a summary JSON mapping repository name to {"registry": [detected vendor ids], "files": n, "seconds": s},
made by scanning the 10 repositories at the commits listed in that document. Output: precision and recall per
repository and overall, over the 36 vendors researched at the time (registry 0.1.x), against
docs/recall-eval-2026-11-ground-truth.json.

    python scripts/recall_rerun.py summary.json
"""

import json
import sys
from pathlib import Path

GT = json.loads((Path(__file__).resolve().parent.parent / "docs" / "recall-eval-2026-11-ground-truth.json")
                .read_text())


def main(path: str) -> None:
    runs = json.loads(Path(path).read_text())
    scope = set(GT["scored_vendors"])
    tp_all = fp_all = fn_all = 0
    print("| Repository | Ground truth | Detected | Precision | Recall | False positives | Misses |")
    print("|---|---|---|---|---|---|---|")
    for name, truth in GT["repositories"].items():
        truth = set(truth)
        found = set(runs[name]["registry"]) & scope
        tp, fp, fn = len(found & truth), sorted(found - truth), sorted(truth - found)
        tp_all, fp_all, fn_all = tp_all + tp, fp_all + len(fp), fn_all + len(fn)
        p = f"{tp / len(found):.2f} ({tp}/{len(found)})" if found else "n/a (0/0)"
        r = f"{tp / len(truth):.2f} ({tp}/{len(truth)})"
        print(f"| {name} | {len(truth)} | {len(found)} | {p} | {r} | {', '.join(fp) or '-'} | {', '.join(fn) or '-'} |")
    print(f"\nOverall precision {tp_all / (tp_all + fp_all):.3f} ({tp_all}/{tp_all + fp_all}), "
          f"recall {tp_all / (tp_all + fn_all):.3f} ({tp_all}/{tp_all + fn_all})")


if __name__ == "__main__":
    main(sys.argv[1])
