# Known limitations

What grema-trace 0.3.0 does not do, and review items deliberately deferred, with the reason.

## Detection

- Detection is regular-expression based. It misses vendors reached through a generic HTTP client with a
  computed URL, configured only in a secrets manager or vendor console, loaded by a tag manager, or used
  from languages other than Python and JavaScript/TypeScript (Go, Java, Ruby and others are scanned only
  for hostnames, env vars and region strings).
- Only the first 4096 characters of a line are examined. Minified bundles and embedded data with longer
  lines are truncated; every output reports how many lines were cut and in which files.
- Files over 1 MB, binary files, symbolic links and built-in directories (`node_modules`, `.git`, `dist`,
  `build`, `target`, `coverage`, virtual environments and others) are skipped and counted in the scope.
- A call that relies on a default region is not seen, so "all known regions are in Canada" can still miss
  a default-region call.
- Zero-retention modes that store data are recognised for Google Speech-to-Text (asynchronous and batch
  recognition) and Azure Speech (batch transcription) only. Other vendors' batch or stateful APIs are not
  recognised in code; for those a registry `zero_retention: default` is verify, never covered.

## Secrets and sharing

- Default outputs contain identifiers, not source lines. Identifiers can still be sensitive (hostnames
  with account ids, directory names); see docs/local-run.md.
- `--show-snippets` redaction is pattern-based and aggressive, and still cannot guarantee that every
  secret shape is caught. Keep snippet outputs internal.

## Registry

- Facts are a snapshot with source URLs and check dates. Several vendor trust pages render only with
  JavaScript; facts that could not be re-read verbatim are `unknown` (see
  registry-research/CORRECTIONS-LOG.md). Re-verify before you rely on a fact.
- The registry has no separate version number; outputs show the tool version and the oldest and newest
  fact check dates instead.

## Deferred review items

| Item | Why deferred |
|---|---|
| Noise from many `unrecognized` imports under one framework (for example 43 `langchain_core.*` imports in langfuse-python) | Cosmetic; it adds review work but never a wrong status or a leak. Collapsing to top-level packages needs care not to hide a real vendor module. Planned for the next release. |
| Treating `zero_retention: default` as ok when the code shows only synchronous or streaming calls (reviewer's preferred H1 fix) | Proving the absence of a storing mode from a static scan is unreliable (calls built dynamically, other services). The conservative rule ships instead: default without `applies_to: all_modes` is verify, and a detected storing call is a gap. |
| Question sets paraphrase third-party questions (HSCC, CHCANYS) | Intentional: the sources reserve their rights; the longest verbatim run is 9 words. Read the original wording at the source. |
| A published, versioned registry separate from the tool | Larger change; the scope line shows tool version and fact check dates meanwhile. |
