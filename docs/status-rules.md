# Status rules

grema-trace gives every detected vendor one status:

- **covered**: every rule that applies passed. No scan reaches this by itself, because every vendor needs an agreement and code does not show one.
- **verify**: nothing contradicts a commitment, but at least one fact is unknown, conditional, or offered but not confirmed as in place.
- **gap**: no covering agreement, or something contradicts a commitment the company has made.

Each rule produces a reason with a level (`ok`, `verify`, `gap`) and a basis (`registry`, `declared`, `detected`, `none`). The vendor status is the worst level across its reasons. Reasons are listed in the register so a reviewer can see why.

Inputs:

- **Registry facts** from `vendors.yaml` (with source URL and check date). A fact value is read as yes, no, unknown, or conditional (any other text, for example `enterprise_only` or `on_request`). A few tokens have a specific meaning: `storage_only` for `canada_region`, `opt_out` for `trains_on_inputs_default`, `default` for `zero_retention`. An unknown fact never passes a rule: it yields verify (or gap where another fact already fails). A declaration that relies on an unknown fact is verify and marked "(declared; registry fact unknown)".
- **Declarations** from `grema-trace.yaml` in the scanned directory (or `--project FILE`). Declarations are the company's own statements. Anybody who can edit the file can type them, so none ever passes a rule: it reads "said, not approved" and stays open (verify). A statement against the vendor (`false`) still counts as a gap. `scripts/approvals.py` asks GitHub which account approved a statement; the scan does not read its result.
- **Detections**: regions found in code and infrastructure (see README).

## Project file

```yaml
commitments:
  data_residency: CA        # country code, or EU
  ai_zero_retention: true   # promised customers that AI vendors keep no copies
  no_training: true         # promised customers that their data is not used for training
vendors:
  openai:
    agreement_signed: true
    zero_retention_enabled: false
    training_opt_out: true
    region: CA              # or a list; where the company has configured processing
    phi: false              # vendor receives no patient data
    note: free text
```

The file is checked strictly, because a mistake in it can silently remove a check:

- A duplicate key anywhere (for example a second `commitments:` block, or `agreement_signed` given twice)
  is an error.
- An unknown key at the top level, under `commitments`, or in a vendor's declarations (a typo such as
  `data_residancy`) is an error.
- A declared vendor id that is not in the registry (a typo such as `open-ai`) is an error.
- Wrong types are an error.

Errors stop the run with exit code 2. `--lenient` turns the first three into warnings. Warnings are then
shown at the top of the Markdown register, in the JSON (`warnings`), at the top of the drafted answers and
in the export bundle, and every vendor gets the reason PRJ-1 (verify), so no vendor is reported as covered
while the project file has problems.

When no commitment is declared, the register says so ("No commitments declared: residency, retention and
training rules were not evaluated"), and it lists any rule group that did not run because its commitment
is missing.

| Rule | When | Level |
|---|---|---|
| PRJ-1 | The project file had problems downgraded to warnings by `--lenient` | verify |

## Detect-only entries (always applies to them)

The built-in registry can include detect-only entries (`src/grema_trace/registry/detect-only.yaml`) for
vendors seen in real repositories that have not been researched yet. All their facts are unknown.

| Rule | When | Level |
|---|---|---|
| REG-1 | The vendor is a detect-only entry | verify (so it can never be covered) |

## Agreement (always applies)

| Rule | Condition | Level |
|---|---|---|
| AGR-1 | Declared `phi: false` | verify, "said, not approved"; the message changes if the code sends extra data to the vendor (an exposure setting) or `agreement_signed: false` is also declared |
| AGR-2 | Declared signed, but registry says no agreement is offered | verify |
| AGR-9 | Declared `agreement_signed: true`, but registry `baa_available` is unknown | verify, "(declared; registry fact unknown)" |
| AGR-3 | Declared `agreement_signed: true` and registry `baa_available` is known | verify, "said, not approved" |
| AGR-4 | Declared `agreement_signed: false` | gap |
| AGR-5 | Not declared; registry `baa_available` is no | gap |
| AGR-6 | Not declared; registry `baa_available` is yes | verify |
| AGR-7 | Not declared; registry `baa_available` is conditional | verify |
| AGR-8 | Not declared; registry `baa_available` is unknown | verify |

## Residency (applies when `commitments.data_residency` is set)

Known regions are the union of detected regions and the declared `region`. Detected regions come from: cloud region strings in infrastructure files (attached to a cloud vendor that is detected by other evidence), region strings on the same line as a vendor's identifier (only when the region's cloud matches the vendor's, or the vendor is independent SaaS), and country labels in a vendor's regional hostnames (`ca.api.openai.com`, `us.i.posthog.com`). A call that sets no region at all is not seen, so "all known regions are in Canada" can still miss a default-region call elsewhere; RES-2 should be read with that in mind.

| Rule | Condition | Level |
|---|---|---|
| RES-0 | Declared `phi: false` (the commitment is read as covering patient data) | verify, "said, not approved", or the same contradictions as AGR-1 |
| RES-8 | A region is declared and the code shows a region in another country (contradiction) | gap, both shown |
| RES-9 | Declared region CA with a CA commitment, but registry `canada_region` is no (contradiction) | gap, both shown |
| RES-1 | Any known region is outside the commitment | gap |
| RES-5 | Known regions are all inside a CA commitment, but registry `canada_region` is `storage_only` (processing happens elsewhere) | gap |
| RES-6 | Known regions are all inside a CA commitment, but registry `canada_region` is no (contradiction to check) | verify |
| RES-7 | Known regions are inside the commitment, but some region strings could not be placed in a country | verify |
| RES-10 | Known regions come only from declarations, and the registry fact they rely on is unknown (`canada_region` for a CA commitment, `regions` otherwise), or, for a commitment other than CA, the registry `regions` do not name the committed country | verify |
| RES-2 | Known regions exist and all are inside the commitment | ok when the code shows a region; verify, "said, not approved", when it is only declared |
| RES-3 | No known region; commitment is CA and registry `canada_region` is no or `storage_only` | gap |
| RES-4 | No known region otherwise | verify |

Rules are checked in the order listed; the first that applies is the result.

RES-4 lists region strings found in the same files that could not be attributed to a vendor, as a hint.

## Zero retention (applies to `llm` and `speech` vendors when `commitments.ai_zero_retention` is true)

| Rule | Condition | Level |
|---|---|---|
| RET-9 | The code calls a mode that stores data (for example Google Speech-to-Text `long_running_recognize`, Azure batch transcription), declared or not | gap, call and registry note shown |
| RET-7 | Declared `zero_retention_enabled: true`, but registry `zero_retention` is no (contradiction) | gap, both shown |
| RET-8 | Declared `zero_retention_enabled: true`, but registry `zero_retention` is unknown | verify, "(declared; registry fact unknown)" |
| RET-1 | Declared `zero_retention_enabled: true` and the registry knows the option | verify, "said, not approved" |
| RET-2 | Declared `zero_retention_enabled: false` | gap |
| RET-3 | Not declared; registry `zero_retention` is no | gap |
| RET-5 | Not declared; registry `zero_retention` is `default` and the fact carries `applies_to: all_modes` | ok |
| RET-6 | Not declared; registry `zero_retention` is `default` without `applies_to: all_modes` | verify, with the registry note and default retention shown |
| RET-4 | Not declared; registry yes, `available`, `on_request`, other conditions, or unknown | verify |

`default` alone means zero retention is the vendor's default for its main mode. Many vendors store data
in other modes (asynchronous or batch transcription, batch and stateful APIs), so `default` passes only
when the fact also carries the machine-readable qualifier `applies_to: all_modes`. The qualifier is set
only when the cited source says so plainly; no shipped vendor carries it today.

## Training (applies to `llm` and `speech` vendors when `commitments.no_training` is true)

| Rule | Condition | Level |
|---|---|---|
| TRN-5 | Declared `training_opt_out: true`, but registry `trains_on_inputs_default` is unknown | verify, "(declared; registry fact unknown)" |
| TRN-1 | Declared `training_opt_out: true` or `false` | verify, "said, not approved", or gap |
| TRN-2 | Not declared; registry `trains_on_inputs_default` is no | ok |
| TRN-3 | Not declared; registry `trains_on_inputs_default` is yes or `opt_out` (trains unless you opt out) | gap |
| TRN-4 | Not declared; registry unknown or conditional | verify |

Rules in each table are checked in the order listed; the first that applies is the result.

The headline counts the vendors with something said and not approved. A repository can ship its own
`grema-trace.yaml`, so read it with care: a declared `phi: false` replaces the agreement and residency rules for
that vendor, so a gap there reads verify.

## What does not affect status

- Data-exposure settings found in code (for example `send_default_pii=True`, full request bodies, session
  replay with masking off, LLM calls wrapped by a tracer) are listed under the vendor and in answer 9, but do
  not change the status. They tell a reviewer where to look, not whether a contract covers it.
- Unrecognized identifiers and unattributed region strings are listed for review only.

## What the status does not mean

"covered" means the rules above passed on the information available. It is not a finding that the vendor relationship is compliant with HIPAA, PHIPA or any other law, and declared facts are only as good as the declaration. Every rule is tested in `tests/test_status.py`.
