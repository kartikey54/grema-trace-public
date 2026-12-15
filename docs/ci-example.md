# Using grema-trace diff in CI

`grema-trace diff` scans the repository and compares the result with an approved baseline register. It
exits 1 when a vendor, or an unrecognized AI-looking identifier, appears that is not in the baseline. A
vendor disappearing or changing status is printed but does not fail the build, unless you pass `--strict`,
which also fails when a status gets worse (covered to verify or gap) or a vendor shows a country it did not
before.

| Exit code | Meaning |
|---|---|
| 0 | No new vendors or unrecognized items |
| 1 | Something new that is not in the baseline |
| 2 | Bad input: unreadable baseline, invalid registry or project file, missing path |

## 1. Create and commit the baseline

```sh
grema-trace scan . --out compliance
git add compliance/vendor-register.json compliance/vendor-register.md
git commit -m "Approved AI vendor baseline"
```

Changes to `compliance/vendor-register.json` are your approval record: route them to whoever signs off on
new vendors (for example with a CODEOWNERS entry for `compliance/`).

## 2. Check every pull request (GitHub Actions)

```yaml
name: vendor-check
on: [pull_request]
jobs:
  vendor-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - name: Fail on vendors not in the approved baseline
        run: uvx --from grema-trace==0.1.0 grema-trace diff --baseline compliance/vendor-register.json .
```

Until the package is published, install from the repository instead, for example
`uvx --from git+https://github.com/OWNER/grema-trace@v0.1.0 grema-trace diff ...`. Pin a version: a newer
registry can recognize more vendors and change results.

Example failure:

```
$ grema-trace diff --baseline compliance/vendor-register.json .
Changes not in the approved baseline (2):
+ posthog (PostHog Cloud): new vendor, status gap
+ unrecognized python-package voyageai: needs review
~ openai: verify -> gap
```

## 3. Approving a new vendor

1. Re-run `grema-trace scan . --out compliance` on the branch.
2. Review the new row and its "Why" reasons in `compliance/vendor-register.md`; update `grema-trace.yaml`
   with what has actually been signed and configured.
3. Commit the updated baseline in the same pull request, so the approval is reviewed with the code.

## Other CI systems

The command is plain: any CI that can run Python 3.10+ can run
`pip install grema-trace && grema-trace diff --baseline compliance/vendor-register.json .` and use the exit
code. It makes no network calls once installed.
