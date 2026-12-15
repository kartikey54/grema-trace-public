# Security policy

## Reporting a problem

Report security problems privately through GitHub's "Report a vulnerability" button on the Security tab
of this repository (private vulnerability reporting). Please do not open a public issue for a security
problem. Include the grema-trace version (`grema-trace --version`), the command you ran and, if you can, a
minimal repository that reproduces it. We aim to acknowledge reports within five working days.

Problems we treat as security issues include:

- a secret, source line or file content appearing in an output that the documentation says excludes it;
- a vendor reported as **covered** when a rule documented in `docs/status-rules.md` should have failed;
- a crafted repository that makes a scan hang, crash or read outside the scanned directory.

A wrong registry fact (for example an agreement or retention value that the vendor's page does not
support) is also worth reporting; see CONTRIBUTING.md for how to correct one with a source.

## What grema-trace accesses

- It reads files under the directory you pass to it. It does not follow symbolic links, skips files over
  1 MB and binary files, examines at most 4096 characters per line, and skips directories such as `.git`,
  `node_modules`, `dist`, `build` and virtual environments.
- It reads `grema-trace.yaml` and `.grematraceignore` from that directory, a project file passed with
  `--project`, a registry passed with `--registry`, and a baseline passed to `diff`.
- It writes only to the output directory you choose (or standard output).

## What it does not do

- No network access of any kind, and no telemetry, analytics or update checks.
- It does not run code from the scanned repository, import it, or invoke a shell or subprocess.
- YAML is loaded with PyYAML's safe loader only.
- It does not read environment variables, git history, or files outside the scanned directory (apart from
  the files you name on the command line).

## What the outputs contain

By default no output contains code excerpts: evidence is a file path, line number, detector and the
matched identifier (package, environment variable name, hostname, module, region string or vendor
token). `--show-snippets` adds redacted, truncated source excerpts to `vendor-register.md` and
`vendor-register.json`; treat those files as internal. Identifiers, paths and hostnames can still be
sensitive (an internal hostname, a database host that contains a project id, a directory name); read
any output before sharing it. See README "What each output contains".
