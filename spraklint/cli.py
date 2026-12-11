"""Unix-style CLI for spraklint (`check`, `fix`, `rules`).

Exit codes:
  0  clean (no faults found) or non-check command succeeded
  1  one or more faults found during `check`
  2  usage or I/O error
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Tuple

from . import DEFAULT_BOOKS, DEFAULT_EXTS, Linter, iter_files, report


def _add_filter_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--book",
        action="append",
        default=[],
        metavar="BOOK",
        help="style book to enable: sr (default), tt, or all (repeatable)",
    )
    p.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="NAME",
        help="only rules matching name prefix, book, or tag (repeatable)",
    )
    p.add_argument(
        "--skip",
        action="append",
        default=[],
        metavar="NAME",
        help="skip rules matching name prefix, book, or tag (repeatable)",
    )
    p.add_argument("--no-quotes", action="store_true", help="do not skip quote-sensitive rules inside quotes")
    p.add_argument("--no-consistency", action="store_true", help="disable document consistency checks")
    p.add_argument("--saldo", action="store_true", help="enable bundled Scope 3 SALDO lexicon checks (CC BY 4.0)")
    p.add_argument("--lexicon", metavar="PATH", help="path to a custom compiled SALDO lexicon (.tsv/.json/.json.gz)")


def _resolve_books(books: Sequence[str]) -> Optional[Tuple[str, ...]]:
    if not books:
        return DEFAULT_BOOKS
    if "all" in books:
        return None
    return tuple(books)


def _parse_exts(ext_arg: Optional[str]) -> Tuple[str, ...]:
    if not ext_arg:
        return DEFAULT_EXTS
    return tuple(e.strip() for e in ext_arg.split(",") if e.strip())


def _iter_jsonl_lines(stream) -> Iterator[str]:
    for line in stream:
        line = line.strip()
        if not line:
            continue
        yield json.loads(line)["text"]


def _resolve_lexicon(args: argparse.Namespace):
    if args.lexicon:
        return args.lexicon
    return True if args.saldo else None


def _run_check(args: argparse.Namespace) -> int:
    linter = Linter(
        books=_resolve_books(args.book),
        only=args.only,
        skip=args.skip,
        skip_quotes=not args.no_quotes,
        consistency=not args.no_consistency,
        stats=not args.no_stats,
        lexicon=_resolve_lexicon(args),
    )

    if args.explain:
        for name, path, detail in linter.explain():
            suffix = f"  [{detail}]" if detail else ""
            print(f"{name:<34} {path:<14}{suffix}")
        return 0

    any_faults = False

    def emit_result(text: str, res, path: Optional[Path] = None, force_json: bool = False) -> None:
        nonlocal any_faults
        if res.faults:
            any_faults = True
        if force_json or args.json:
            payload = res.to_dict(fitted=linter.fitted)
            if path is not None:
                payload["path"] = str(path)
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(report(text, res, path=path, fitted=linter.fitted, show_stats=args.show_stats))

    paths = args.paths
    # Stdin mode (no paths or "-")
    if not paths or paths == ["-"]:
        if args.jsonl:
            texts = _iter_jsonl_lines(sys.stdin)
            for res in linter.check_iter(texts, workers=args.workers):
                if res.faults:
                    any_faults = True
                print(json.dumps(res.to_dict(fitted=linter.fitted), ensure_ascii=False))
        else:
            text = sys.stdin.read()
            emit_result(text, linter.check(text))
        return 1 if any_faults else 0

    # Files and/or directories
    exts = _parse_exts(args.ext)
    try:
        files = list(iter_files(paths, exts=exts))
    except FileNotFoundError as exc:
        print(f"spraklint: {exc}: no such file or directory", file=sys.stderr)
        return 2

    show_path = len(files) > 1 or any(Path(p).is_dir() for p in paths)

    for file_path in files:
        if args.jsonl or file_path.suffix.lower() == ".jsonl":
            with file_path.open(encoding="utf-8") as fh:
                for res in linter.check_iter(_iter_jsonl_lines(fh), workers=args.workers):
                    if res.faults:
                        any_faults = True
                    print(json.dumps(res.to_dict(fitted=linter.fitted), ensure_ascii=False))
        else:
            text = file_path.read_text(encoding="utf-8")
            res = linter.check(text)
            emit_result(text, res, path=file_path if show_path else None)

    return 1 if any_faults else 0


def _run_fix(args: argparse.Namespace) -> int:
    linter = Linter(
        books=_resolve_books(args.book),
        only=args.only,
        skip=args.skip,
        skip_quotes=not args.no_quotes,
        consistency=not args.no_consistency,
        stats=False,
        lexicon=_resolve_lexicon(args),
    )

    paths = args.paths
    if not paths or paths == ["-"]:
        sys.stdout.write(linter.fix(sys.stdin.read()))
        return 0

    exts = _parse_exts(args.ext)
    try:
        files = list(iter_files(paths, exts=exts))
    except FileNotFoundError as exc:
        print(f"spraklint: {exc}: no such file or directory", file=sys.stderr)
        return 2

    if not args.in_place:
        if len(files) != 1 or Path(paths[0]).is_dir():
            print(
                "spraklint fix: refusing to write multiple files or a directory to stdout; pass --in-place (-i)",
                file=sys.stderr,
            )
            return 2
        sys.stdout.write(linter.fix(files[0].read_text(encoding="utf-8")))
        return 0

    changed = 0
    for file_path in files:
        old = file_path.read_text(encoding="utf-8")
        new = linter.fix(old)
        if new != old:
            file_path.write_text(new, encoding="utf-8")
            changed += 1
    print(f"spraklint fix: updated {changed} of {len(files)} file(s)", file=sys.stderr)
    return 0


def _run_rules(args: argparse.Namespace) -> int:
    linter = Linter(
        books=_resolve_books(args.book),
        only=args.only,
        skip=args.skip,
        consistency=not args.no_consistency,
        stats=False,
        lexicon=_resolve_lexicon(args),
    )
    print(linter.rules())
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="spraklint",
        description="Fast single-pass Swedish text linter (stdin, files, directories, JSONL).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="check stdin, files, directories, or JSONL streams")
    p_check.add_argument("paths", nargs="*", help="files or directories (none or '-' reads stdin)")
    _add_filter_args(p_check)
    p_check.add_argument("--json", action="store_true", help="emit JSON instead of text report")
    p_check.add_argument("--jsonl", action="store_true", help='treat input as JSONL with a "text" field per line')
    p_check.add_argument("--no-stats", action="store_true", help="skip computing LIX/OVIX/MTLD document stats")
    p_check.add_argument("--show-stats", action="store_true", help="include stats summary line in text report")
    p_check.add_argument("--ext", metavar="EXTS", help="comma-separated file extensions for directory walks (default: .txt,.md,.rst)")
    p_check.add_argument("--workers", type=int, default=1, help="parallel workers for JSONL streams")
    p_check.add_argument("--explain", action="store_true", help="show compiled matching path for each active rule")
    p_check.set_defaults(func=_run_check)

    p_fix = sub.add_parser("fix", help="apply suggested replacements (stdout by default, or --in-place)")
    p_fix.add_argument("paths", nargs="*", help="files or directories (none or '-' reads stdin)")
    _add_filter_args(p_fix)
    p_fix.add_argument("-i", "--in-place", action="store_true", help="modify files in place")
    p_fix.add_argument("--ext", metavar="EXTS", help="comma-separated file extensions for directory walks")
    p_fix.set_defaults(func=_run_fix)

    p_rules = sub.add_parser("rules", help="print active rules with examples (for readers or LLM prompts)")
    _add_filter_args(p_rules)
    p_rules.set_defaults(func=_run_rules)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
