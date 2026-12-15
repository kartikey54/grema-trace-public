"""Command-line interface."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from grema_trace import __version__, review
from grema_trace.answers import FIVE_STATE, answers_json, list_sets, load_set, render_answers
from grema_trace.diff import diff_registers
from grema_trace.evaluate import EvaluationError, evaluation_json, render_evaluation, run_evaluation
from grema_trace.export import render_bundle_json, render_bundle_markdown
from grema_trace.project import PROJECT_FILE, ProjectError, check_vendor_ids, load_project
from grema_trace.register import build_register
from grema_trace.registry import BUILTIN_REGISTRY, RegistryError, load_registry
from grema_trace.render import render_json, render_markdown, render_mermaid, scope_text, summary_line


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--registry", default=argparse.SUPPRESS, metavar="PATH",
                        help="use this vendor registry instead of the built-in one")
    scan_common = argparse.ArgumentParser(add_help=False)
    scan_common.add_argument("path", nargs="?", default=".", help="repository to scan (default: .)")
    scan_common.add_argument("--project", metavar="FILE",
                             help=f"project declarations file (default: PATH/{PROJECT_FILE})")
    scan_common.add_argument("--lenient", action="store_true",
                             help="treat duplicate or unknown keys and unknown vendor ids in the project file as "
                                  "warnings instead of errors (no vendor is then reported as covered)")

    p = argparse.ArgumentParser(prog="grema-trace", parents=[common],
                                description="Generate an AI vendor register from a repository. Local and offline.")
    p.add_argument("--version", action="version", version=f"grema-trace {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("scan", parents=[common, scan_common], help="write the vendor register")
    s.add_argument("--format", choices=["md", "json", "both"], default="both")
    s.add_argument("--out", default="grema-trace-out", metavar="DIR", help="output directory")
    s.add_argument("--stamp", action="store_true", help="include a generation timestamp")
    s.add_argument("--show-snippets", action="store_true",
                   help="add redacted, truncated source excerpts to the evidence (internal use only; the default "
                        "shows file:line and the matched identifier)")

    set_help = "question set: a shipped id (see --list-sets) or a YAML file (default: generic)"
    a = sub.add_parser("answers", parents=[common, scan_common], help="draft due-diligence answers")
    a.add_argument("--set", default="generic", metavar="SET", help=set_help)
    a.add_argument("--list-sets", action="store_true", help="list the shipped question sets and exit")
    a.add_argument("--format", choices=["md", "json"], default="md")
    a.add_argument("--out", metavar="DIR", help="write the answers into DIR instead of printing")

    e = sub.add_parser("export", parents=[common, scan_common],
                       help="write a shareable summary (register and answers) without code excerpts")
    e.add_argument("--set", default="generic", metavar="SET", help=set_help)
    e.add_argument("--format", choices=["md", "json", "both"], default="both")
    e.add_argument("--out", default="grema-trace-summary", metavar="DIR", help="output directory")
    e.add_argument("--hash-paths", action="store_true",
                   help="replace file paths with stable hashes (hides directory and file names)")

    d = sub.add_parser("diff", parents=[common, scan_common], help="fail when a vendor is not in the baseline")
    d.add_argument("--baseline", required=True, metavar="FILE", help="approved vendor-register.json")
    d.add_argument("--strict", action="store_true",
                   help="also fail when a status gets worse or a vendor shows a new country")

    ev = sub.add_parser("evaluate", parents=[common],
                        help="evaluate a decision dataset natively against the thresholds in grema-trace.yaml")
    ev.add_argument("path", nargs="?", default=".", help="repository holding grema-trace.yaml (default: .)")
    ev.add_argument("--project", metavar="FILE", help=f"project file (default: PATH/{PROJECT_FILE})")
    ev.add_argument("--format", choices=["md", "json"], default="md")
    ev.add_argument("--out", metavar="DIR", help="write evaluation.<md|json> into DIR instead of printing")

    rv = sub.add_parser("review", help="append-only, hash-chained log of reviewer decisions on findings")
    rvsub = rv.add_subparsers(dest="review_command", required=True)
    ra = rvsub.add_parser("add", help="append one decision (validate, reject, modify or annotate)")
    ra.add_argument("log", help="the JSONL log file (created if missing)")
    ra.add_argument("--actor", required=True, help="who made the decision")
    ra.add_argument("--action", required=True, choices=review.ACTIONS)
    ra.add_argument("--finding", required=True, metavar="ID", help="the finding reviewed, for example 6.3.1")
    ra.add_argument("--reason", default="", help="rationale (required for reject and annotate)")
    ra.add_argument("--before", metavar="TEXT", help="the original value (modify)")
    ra.add_argument("--after", metavar="TEXT", help="the changed value (modify)")
    ra.add_argument("--time", metavar="ISO8601", help="entry time (default: now, UTC)")
    rver = rvsub.add_parser("verify", help="check the hash chain; exit 1 if the log was altered")
    rver.add_argument("log", help="the JSONL log file")
    rver.add_argument("--head", metavar="HASH", help="expected hash of the last entry (detects truncation)")

    r = sub.add_parser("registry", help="registry tools")
    rsub = r.add_subparsers(dest="registry_command", required=True)
    v = rsub.add_parser("validate", help="validate a registry file against the schema")
    v.add_argument("file", nargs="?", default=None, help="registry YAML (default: built-in)")
    return p


def _err(msg: str) -> None:
    print(f"grema-trace: {msg}", file=sys.stderr)


def _project(args) -> dict:
    root = Path(args.path)
    if not root.is_dir():
        raise FileNotFoundError(f"not a directory: {root}")
    lenient = getattr(args, "lenient", False)
    if args.project:
        return load_project(Path(args.project), required=True, lenient=lenient)
    return load_project(root / PROJECT_FILE, lenient=lenient)


def _evaluation(project: dict) -> dict | None:
    """Run the project's native evaluation, with data paths relative to the project file."""
    if not project.get("evaluation"):
        return None
    return run_evaluation(project["evaluation"], Path(project["path"]).parent)


def _register(args, registry, project: dict) -> dict:
    root = Path(args.path)
    check_vendor_ids(project, registry, lenient=args.lenient)
    for w in project["warnings"]:
        _err(f"warning: {w}")
    stamp = None
    if getattr(args, "stamp", False):
        stamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return build_register(root, registry, project, stamp=stamp,
                          show_snippets=getattr(args, "show_snippets", False))


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)

    if args.command == "registry":
        target = args.file or getattr(args, "registry", None)
        try:
            reg = load_registry(target)
        except RegistryError as e:
            _err(str(e))
            return 1
        n_only = sum(1 for v in reg.vendors if v.get("detect_only"))
        extra = f", plus {n_only} detect-only entries without facts" if n_only else ""
        print(f"OK: {target or BUILTIN_REGISTRY} ({len(reg.vendors) - n_only} vendors{extra})")
        return 0

    if args.command == "review":
        return _review(args)

    if args.command == "evaluate":
        try:
            project = _project(args)
            if not project.get("evaluation"):
                _err(f"no evaluation: section in {project.get('path') or Path(args.path) / PROJECT_FILE}")
                return 2
            result = _evaluation(project)
        except (ProjectError, EvaluationError, FileNotFoundError) as e:
            _err(str(e))
            return 2
        text = (evaluation_json(result, __version__) if args.format == "json"
                else render_evaluation(result, __version__))
        if args.out:
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"evaluation.{args.format}").write_text(text, encoding="utf-8")
            print(f"Wrote {out / f'evaluation.{args.format}'}")
        else:
            sys.stdout.write(text)
        gaps = [f for f in result["findings"] if f["level"] == "gap"]
        return 1 if gaps else 0

    if args.command == "answers" and args.list_sets:
        for m in list_sets():
            print(f"{m['id']}: {m['name']} ({m['publisher']}, {m['date']}) {m['url']}")
        return 0

    try:
        qset = load_set(args.set) if args.command in ("answers", "export") else None
    except ValueError as e:
        _err(str(e))
        return 2

    try:
        registry = load_registry(getattr(args, "registry", None))
        if args.command == "diff":
            try:
                baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                _err(f"cannot read baseline {args.baseline}: {e}")
                return 2
        project = _project(args)
        register = _register(args, registry, project)
        context = None
        if qset is not None and qset["set"].get("assessment") == FIVE_STATE:
            context = {"system": project.get("system", {}), "evaluation": _evaluation(project)}
    except (RegistryError, ProjectError, EvaluationError, FileNotFoundError) as e:
        _err(str(e))
        return 2

    if args.command == "scan":
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        written = []
        if args.format in ("md", "both"):
            (out / "vendor-register.md").write_text(render_markdown(register), encoding="utf-8")
            written.append("vendor-register.md")
        if args.format in ("json", "both"):
            (out / "vendor-register.json").write_text(render_json(register), encoding="utf-8")
            written.append("vendor-register.json")
        (out / "data-flow.mmd").write_text(render_mermaid(register), encoding="utf-8")
        written.append("data-flow.mmd")
        s = register["summary"]
        print(f"{summary_line(register)} {s['unrecognized']} unrecognized to review.")
        print(f"Wrote {', '.join(str(out / w) for w in written)}")
        return 0

    if args.command == "answers":
        sid = qset["set"]["id"]
        text = (answers_json(register, qset, context) if args.format == "json"
                else render_answers(register, qset, context))
        if args.out:
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            name = "answers.md" if (sid, args.format) == ("generic", "md") else f"answers-{sid}.{args.format}"
            (out / name).write_text(text, encoding="utf-8")
            print(f"Wrote {out / name}")
        else:
            sys.stdout.write(text)
        return 0

    if args.command == "export":
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        written = []
        if args.format in ("md", "both"):
            text = render_bundle_markdown(register, qset, args.hash_paths, context)
            (out / "grema-trace-summary.md").write_text(text, encoding="utf-8")
            written.append(out / "grema-trace-summary.md")
        if args.format in ("json", "both"):
            text = render_bundle_json(register, qset, args.hash_paths, context)
            (out / "grema-trace-summary.json").write_text(text, encoding="utf-8")
            written.append(out / "grema-trace-summary.json")
        print(f"Wrote {', '.join(map(str, written))} (no code excerpts; see docs/local-run.md)")
        return 0

    code, text = diff_registers(baseline, register, strict=args.strict)
    sys.stdout.write(text + "".join(f"Warning: {w}\n" for w in register["warnings"]) + scope_text(register) + "\n")
    return code


def _review(args) -> int:
    if args.review_command == "verify":
        if not Path(args.log).is_file():
            _err(f"no review log at {args.log}")
            return 2
        problems = review.verify_log(args.log, head=args.head)
        if problems:
            print(f"FAILED: {args.log} does not verify")
            for x in problems:
                print(f"- {x}")
            return 1
        entries = review.read_log(args.log)
        head = entries[-1]["hash"] if entries else review.GENESIS
        print(f"OK: {args.log} ({len(entries)} entries, chain intact). Head hash: {head}")
        return 0
    try:
        e = review.append(args.log, args.actor, args.action, args.finding, reason=args.reason, before=args.before,
                          after=args.after, time=args.time)
    except review.ReviewError as err:
        _err(str(err))
        return 2
    print(f"Appended entry {e['seq']} ({e['action']} {e['finding']} by {e['actor']}). Head hash: {e['hash']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
