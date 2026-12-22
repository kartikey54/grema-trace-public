# Requirement sets with five-state results, native evaluation, and the review log

Three pieces for assessing an automated decision system against a Government of Canada instrument. They
are engineering aids: none of them states that a system complies with anything.

## Five-state requirement sets (`gc-dadm`)

`grema-trace answers path/to/repo --set gc-dadm` assesses the repository against the Treasury Board
*Directive on Automated Decision-Making* (amended 2025-06-24): every requirement in section 6 (6.1.1 to
6.5.2, 27 clauses), with the seven rows of Appendix C (notice, explanation, peer review, GBA Plus,
training, human involvement, approval) attached to the clause each row cites, per impact level.

Each requirement is classed like any other question set: `evidence` (5), `declared` (7) or `policy` (15).
A set with `assessment: five-state` in its metadata also gets a result per requirement:

| Result | When |
|---|---|
| met | The evidence rule supports the requirement |
| partially met | Part of the requirement is evidenced (for example tested, but a metric is outside its threshold) |
| not met | The evidence contradicts it (a vendor gap) or the declaration says it is not in place |
| not applicable | The requirement applies only at impact levels other than the declared one |
| unable to determine | No evidence the tool can read: policy items, missing declarations, a declaration that says yes ("said, not approved"), no evaluation configured |

Confidence is the mean weight of the evidence bases the result rests on: detected or evaluated 0.9,
registry 0.6, declared 0.3, none 0. Levels: high (0.75 or more), medium (0.5 or more), low (above 0),
none. "unable to determine" always has confidence none. A `true` in
`grema-trace.yaml` never gives "met": anybody who can edit the file can type it.

Evidence rules: `vendor_status` (6.3.6, the vendor register's statuses), `ci_check` (6.1.3, a CI vendor
change check), `evaluation_tested` (6.3.1) and `evaluation_monitored` (6.3.2) from the native evaluation
below, and `declared` (a `system:` key in `grema-trace.yaml`). 6.2.6 lists the proprietary AI components
found but cannot decide the requirement. 6.3.1 is met only when every checked metric is within its
threshold and at least one bias metric (demographic parity or disparate impact) was checked. A `true`
declaration gives unable to determine with the reason "Said, not approved"; a `false` gives not met.

The system is declared in `grema-trace.yaml`:

```yaml
system:
  name: Quillmoor follow-up flag
  impact_level: II            # I-IV (or 1-4), from the Algorithmic Impact Assessment
  aia_published: true         # 6.1.1
  peer_review_published: false  # 6.3.7
  gba_plus_completed: false   # 6.3.8
  training_provided: false    # 6.3.9
  human_involvement: true     # 6.3.13
  approval_obtained: false    # 6.3.14
  recourse_options: false     # 6.4.1
```

Example: [Quillmoor with gc-dadm](../examples/quillmoor-scribe/out/answers-gc-dadm.md).

Limits: the impact level is also only what somebody typed, and at level I it makes 6.3.7 and 6.3.8 not
applicable; confidence does not yet decay with the age of the evidence; the declared results are not checked
against documents; the clause paraphrases must be read with the source text.

## Native evaluation (`grema-trace evaluate`)

`grema-trace evaluate path/to/repo` reads a decision CSV named in `grema-trace.yaml` and computes, in pure
Python with no third-party evaluation or fairness libraries:

- accuracy, precision and recall of the decision column against the outcome column;
- per group: rows, selection rate (share of positive decisions) and accuracy;
- demographic-parity difference: highest minus lowest group selection rate;
- disparate-impact ratio: lowest over highest group selection rate (the four-fifths rule form);
- population stability index (PSI) of a score column between baseline rows and current rows:
  `sum((current - baseline) * ln(current / baseline))` over equal-width bins set on the baseline range,
  with values outside the range in the outer bins and an empty bin counted as 0.0001.

When `period` and `baseline` are set, performance and parity are computed on the current rows and drift
compares them with the baseline rows. Each threshold that a metric misses becomes a finding (level gap);
a metric that cannot be computed (no positive decisions for precision, one group only, no score column)
becomes a verify finding; so does PSI when every baseline score is the same value. The outcome and
decision columns together must hold the positive value and one other value (a `yes`/`no` column with
`positive: "1"` is an error, not a column of negatives); rows with missing fields are errors; a UTF-8
byte-order mark is accepted. Exit code 1 when a gap finding exists, 2 on a configuration error.

```yaml
evaluation:
  data: data/followup-decisions.csv   # relative to grema-trace.yaml
  label: needed_followup              # outcome column
  prediction: flagged                 # decision column
  positive: "1"                       # value meaning positive (default "1")
  group: language                     # optional: groups for parity
  score: score                        # optional: numeric column for drift
  period: window                      # optional: column splitting baseline and current rows
  baseline: reference                 # its value for baseline rows
  bins: 10                            # optional, default 10
  thresholds:                         # any subset
    accuracy_min: 0.85
    precision_min: 0.80
    recall_min: 0.80
    demographic_parity_diff_max: 0.10
    disparate_impact_min: 0.80
    psi_max: 0.20
```

`--format json` and `--out DIR` (writes `evaluation.md` or `evaluation.json`) work as for `answers`. The
`gc-dadm` set uses the same evaluation for 6.3.1 and 6.3.2. The metrics are checked against
hand-computed values in `tests/test_evaluate.py`. Example:
[Quillmoor evaluation](../examples/quillmoor-scribe/out/evaluation.md), on a synthetic dataset made by
`scripts/make_quillmoor_decisions.py`.

## Review log (`grema-trace review`)

Reviewer decisions on findings go to an append-only JSONL file. Each entry records `seq`, `time`,
`actor`, `action` (validate, reject, modify or annotate), `finding`, `before`, `after`, `reason`, the
previous entry's hash (`prev`, 64 zeros for the first) and its own `hash`: SHA-256 of the entry without
`hash`, as sorted compact JSON.

```sh
grema-trace review add review.jsonl --actor j.tremblay --action reject --finding 6.1.3 \
  --reason "the CI check is not an AIA review"
grema-trace review add review.jsonl --actor j.tremblay --action modify --finding 6.3.1 \
  --before "partially met" --after "not met" --reason "no corrective action on record"
grema-trace review verify review.jsonl                 # exit 1 if any entry was altered
grema-trace review verify review.jsonl --head <hash>   # also detects entries cut from the end
```

`reject` and `annotate` need a reason; `modify` needs a before and an after that differ. `verify` reports
an edited entry (hash mismatch), a removed, inserted or reordered entry (broken link or sequence) and
unknown or duplicated fields. Entries are written as ASCII JSON, one per line. A chain alone cannot see the last entries being cut off, so keep the head hash that
`add` and `verify` print somewhere else and pass it with `--head`. `add` refuses to append to a log that
does not verify.

Not yet: reviewer roles and maker-checker separation, signed entries, and linking a re-run's results to
earlier reviewed versions.
