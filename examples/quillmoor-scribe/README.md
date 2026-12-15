# Quillmoor Scribe (fictional demo repository)

**This repository is fictional.** Quillmoor Health Inc. does not exist. The code is a non-functional stub
that exists only so `grema-trace` has something realistic to scan. Every key, account ID, DSN and hostname
prefix in it is a placeholder. It mirrors the fictional "Quillmoor Health" ambient AI scribe used in the
Grema sample audit report.

Shape of the pretend product: a React web app records a visit, a FastAPI backend on EKS in AWS
`ca-central-1` transcribes it, drafts a note with an LLM, retrieves prior-visit context from a vector
store, and reports errors, traces and product analytics to third-party tools.

`grema-trace.yaml` holds what the fictional company says it has signed and promised. The generated
register, diagram and drafted answers are in `out/`. Regenerate with:

```sh
grema-trace scan examples/quillmoor-scribe --out examples/quillmoor-scribe/out
grema-trace answers examples/quillmoor-scribe --out examples/quillmoor-scribe/out
grema-trace answers examples/quillmoor-scribe --set gc-dadm --out examples/quillmoor-scribe/out
grema-trace evaluate examples/quillmoor-scribe --out examples/quillmoor-scribe/out
```

`grema-trace.yaml` also declares the scribe's follow-up flag (it flags visits for clinician follow-up) as
an impact level II automated decision system, and points `evaluation:` at `data/followup-decisions.csv`,
a synthetic decision log made by `scripts/make_quillmoor_decisions.py`. `out/review.jsonl` is a sample
reviewer log; `grema-trace review verify examples/quillmoor-scribe/out/review.jsonl` checks it.
