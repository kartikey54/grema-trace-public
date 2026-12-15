# Run it yourself, share only the summary

A company that does not want to give a reviewer access to its repository can run grema-trace on its own
machine and send only a summary bundle. The scan is local and offline: no network calls, no telemetry.

```sh
pip install -e .               # from a clone; or: uvx --from . grema-trace ...
grema-trace export path/to/repo --set hscc-ai --out summary
grema-trace export path/to/repo --set hscc-ai --hash-paths --out summary   # also hide file names
```

This writes two files with the same content (use `--format md` or `--format json` for one):

- `summary/grema-trace-summary.md`: the register and the drafted answers, readable as one document.
- `summary/grema-trace-summary.json`: the same as data, with a `bundle` block that lists what is and is
  not included, the redacted `register`, and the `answers` for the chosen set.

`--set` takes any set from `grema-trace answers --list-sets` or a YAML file (default: `generic`). Review
both files before sending them; they are plain text.

## What the bundle contains

- The name of the scanned directory and the scan scope: files scanned, files skipped by reason (ignored,
  binary, over 1 MB, unreadable), built-in skipped directory names, lines cut at 4096 characters (with the
  file paths), the `.grematraceignore` patterns, and the registry with its check dates.
- Any project-file warnings (only with `--lenient`), shown at the top.
- Each detected vendor: name, category, status (covered, verify, gap) and the rule reasons behind it.
- For each detection: the file path, line number, detector name, and the identifier that matched (a
  package name, environment variable name, hostname, module name or region string).
- Regions found, with file path and line.
- Settings that send more data than a vendor's defaults, and calls to modes that store data, as a
  description, a short setting name (for example `send_default_pii`) and file path and line.
- Registry facts for each vendor with their source URL and check date.
- Commitments and per-vendor declarations from `grema-trace.yaml`, as stated by the company.
- Identifiers that look like AI services but match no registry entry, with file path and line.
- Region strings not attributed to a vendor, with file path and line.
- The path and line of a `grema-trace diff` step in CI, if one was found.
- Drafted answers for the chosen question set, which cite file paths and lines only.

## What the bundle does not contain

- No code excerpts. Every matched source line (the `match` field in the full register) is replaced by
  the identifier alone: for example `import openai` becomes `openai`, and
  `OPENAI_BASE_URL = os.getenv(...)` becomes `OPENAI_BASE_URL` or the hostname. Unattributed region
  lines become the region string; exposure lines become a setting name. Since 0.3.0 the default `scan`
  output is built the same way; only `scan --show-snippets` contains excerpts, and the bundle never does.
- No file contents, no environment values or secrets, no git history, and not the repository itself.

File paths, identifiers and hostnames can still reveal something. Look for these before you share:

- Hostnames that contain an account or project identifier: `db.<project-ref>.supabase.co`,
  `<cluster>.mongodb.net`, `<account>.blob.core.windows.net`, `<resource>.openai.azure.com`, a Sentry
  ingest host.
- Directory and file names that describe data or environments, for example
  `secrets-prod-patients/.env.production`. `--hash-paths` replaces every path with a stable hash
  (`file-1a2b3c4d5e.py`) so the reviewer still sees how many places and files are involved.
- Internal module names, environment variable names and the scanned directory name.

Read the bundle before sharing it and remove anything you consider sensitive.

The test `tests/test_question_sets.py::test_bundle_leaks_no_source_lines` checks that no line of the
demo repository's source (12 characters or longer) appears in either bundle file.

## What a reviewer can and cannot do with it

A reviewer can see which AI and data vendors the code uses, where, under which registry terms, and which
answers rely on the company's own declarations. A reviewer cannot verify that the bundle came from the
full repository or an unmodified run; for that they need repository access or to watch the run. Like
all grema-trace output, the bundle is an engineering aid, not legal advice or a compliance attestation.
