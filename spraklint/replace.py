"""Declarative replacement evaluator (runs only on matched spans)."""
from __future__ import annotations

import functools
import re
from typing import Any, Optional

# What stands before a hit that opens a sentence: start of text or sentence stop,
# followed by spaces, quotes, or opening punctuation.
OPENS = re.compile(r'(?:\A|[.!?\n])[ \t"”»(–-]*\Z')
_NON_ALPHA = re.compile(r"[^a-zåäö]")
_TAIL_WORD = re.compile(r"\w+$")


@functools.lru_cache(maxsize=64)
def _compile_sub(pattern: str) -> re.Pattern:
    return re.compile(pattern)


def _eval_raw(spec: Any, match: re.Match, text: str) -> Optional[str]:
    if spec is None:
        return None
    if isinstance(spec, str):
        return match.expand(spec)

    op = spec["op"]
    raw = match.group(0)

    if op == "template":
        unless_after = spec.get("unless_followed_by")
        if unless_after and text.startswith(unless_after, match.end()):
            return None
        return match.expand(spec["template"])

    if op == "lower":
        return raw.lower()

    if op == "lower_first":
        return raw[:1].lower() + raw[1:]

    if op == "upper_first":
        return raw[:1].upper() + raw[1:]

    if op == "capitalize_nocolon":
        return raw.capitalize().replace(":", "")

    if op == "str_replace":
        res = raw.replace(spec["old"], spec["new"])
        return res.lower() if spec.get("lower") else res

    if op == "strip_last":
        n = int(spec["n"])
        return raw[:-n] if n else raw

    if op == "remove_spaces":
        return "".join(raw.split())

    if op == "sub":
        return _compile_sub(spec["pattern"]).sub(spec["repl"], raw)

    if op == "sub_group":
        g_idx = int(spec["group"])
        subbed = _compile_sub(spec["pattern"]).sub(spec["repl"], match.group(g_idx))
        args = [match.group(i) or "" for i in range(len(match.groups()) + 1)]
        return spec["template"].format(*args, subbed=subbed)

    if op == "map":
        key = raw.lower() if spec.get("lower", True) else raw
        if spec.get("alpha_only"):
            key = _NON_ALPHA.sub("", key)
        if spec.get("allow_missing"):
            return spec["table"].get(key)
        return spec["table"][key]

    if op == "map_group":
        unless = spec.get("unless_group_eq")
        if unless and match.group(int(unless[0])) == unless[1]:
            return None
        g_idx = int(spec["group"])
        val = match.group(g_idx) or ""
        key = val.lower() if spec.get("lower", True) else val
        if spec.get("passthrough"):
            mapped = spec["table"].get(key, val)
        else:
            mapped = spec["table"][key]
        args = [match.group(i) or "" for i in range(len(match.groups()) + 1)]
        return spec["template"].format(*args, mapped=mapped)

    if op == "map_tail_word":
        table = spec["table"]
        use_lower = spec.get("lower", True)
        return _TAIL_WORD.sub(
            lambda wm: table[wm.group().lower() if use_lower else wm.group()],
            raw,
        )

    if op == "map_genitive":
        base = match.group(int(spec["group"]))
        gen = match.group(int(spec["genitive_group"])) or ""
        new = spec["table"][base]
        return new if new.endswith("s") else new + gen

    if op == "first_group":
        for g_idx, tmpl in spec["branches"]:
            val = match.group(int(g_idx))
            if val:
                return tmpl.format(g=val)
        return None

    if op == "if_any_group":
        if any(match.group(int(g)) for g in spec["groups"]):
            return spec["then"]
        return spec["else"]

    if op == "join_groups":
        return spec["sep"].join(g for g in match.groups() if g)

    if op == "upper_group":
        g_idx = int(spec["group"])
        args = [match.group(i) or "" for i in range(len(match.groups()) + 1)]
        return spec["template"].format(*args, upper=(match.group(g_idx) or "").upper())

    if op == "prefix_branch":
        return spec["then"] if raw[:1] in spec["chars"] else spec["else"]

    raise ValueError(f"Unknown replacement op: {op!r}")


def apply_replace(spec: Any, match: re.Match, text: str) -> Optional[str]:
    """Compute suggested replacement for a regex match, with sentence-start capitalization."""
    new = _eval_raw(spec, match, text)
    if new is None:
        return None
    raw = match.group(0)
    if new and raw[:1].isupper() and OPENS.search(text, max(0, match.start() - 8), match.start()):
        new = new[:1].upper() + new[1:]
    return None if new == raw else new


def apply_replace_span(spec: Any, text: str, start: int, end: int) -> Optional[str]:
    """Compute replacement for a pure-token match (no capture groups needed)."""
    if spec is None:
        return None
    raw = text[start:end]
    if isinstance(spec, str):
        new = spec
    else:
        op = spec["op"]
        if op == "lower":
            new = raw.lower()
        elif op == "lower_first":
            new = raw[:1].lower() + raw[1:]
        elif op == "upper_first":
            new = raw[:1].upper() + raw[1:]
        elif op == "remove_spaces":
            new = "".join(raw.split())
        elif op == "strip_last":
            n = int(spec["n"])
            new = raw[:-n] if n else raw
        elif op == "str_replace":
            new = raw.replace(spec["old"], spec["new"])
            if spec.get("lower"):
                new = new.lower()
        elif op == "map":
            key = raw.lower() if spec.get("lower", True) else raw
            if spec.get("alpha_only"):
                key = _NON_ALPHA.sub("", key)
            new = spec["table"].get(key) if spec.get("allow_missing") else spec["table"][key]
        elif op == "prefix_branch":
            new = spec["then"] if raw[:1] in spec["chars"] else spec["else"]
        else:
            raise ValueError(f"Span replacement does not support op={op!r}")

    if new is None:
        return None
    if new and raw[:1].isupper() and OPENS.search(text, max(0, start - 8), start):
        new = new[:1].upper() + new[1:]
    return None if new == raw else new
