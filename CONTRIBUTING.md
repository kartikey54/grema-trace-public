# Contributing

Thanks for helping. Two kinds of change are most useful: registry corrections and detector fixes.

## Adding or correcting a registry fact

Registry facts live in `src/grema_trace/registry/vendors.yaml`. Each fact is:

```yaml
baa_available:
  value: yes                      # yes, no, unknown, or a token such as on_request, enterprise_only
  source_url: https://vendor.example/legal/baa
  checked: 2026-11-13             # the date you read the page
  note: 'Quote: "the exact sentence from the page that supports the value".'
```

Rules:

1. **Cite the vendor's own page.** Use a page the vendor publishes (docs, legal terms, trust center,
   DPA). Third-party articles and search summaries are not sources.
2. **Quote verbatim.** Copy the sentence that supports the value exactly as it appears on the page. Check
   it against the raw page (for example `curl -sL URL | grep -F 'the sentence'`). Summaries are not quotes. If the page only renders with JavaScript and you cannot see the text,
   say so in the note.
3. **When the evidence is weak, choose the conservative value.** If the page does not clearly support
   `yes`, use `on_request` (the vendor says it can be arranged) or `unknown`. An unknown fact yields
   verify, which is safe; a wrong yes can turn a vendor covered, which is not.
4. **`zero_retention: default` needs care.** Use `default` when zero retention is the vendor's default
   for its main mode. Add `applies_to: all_modes` only if the cited page says plainly that no mode or
   feature stores customer data. Leave it out otherwise.
5. **Log the change.** Add an entry to `registry-research/CORRECTIONS-LOG.md` (before, after, URL, date)
   and a line to `CHANGELOG.md`.
6. Run `grema-trace registry validate`, `pytest -q` and `ruff check .`.

## Code changes

- Write a failing test first, then the fix. Tests live in `tests/`; every status rule has a test in
  `tests/test_status.py`.
- Keep detectors regular-expression based and linear: anchor repeated character classes with a
  lookbehind or bound them, and add a case to `tests/test_perf.py` for any new pattern that could scan a
  long run.
- Never put source text into an output by default. New evidence fields carry an identifier, not a line.
- If an intended change alters the demo outputs, regenerate them with `UPDATE_GOLDEN=1 pytest
  tests/test_golden.py` and review the diff.
- Use plain hyphens or commas, not em-dashes, in code, docs and outputs.

## Conduct

See CODE_OF_CONDUCT.md.
