"""Bounded model inputs and whole-file diagnostic summaries."""
from collections import Counter
import re

ERROR = re.compile(r"\b(?:error|exception|failed|failure|fatal|timeout|timed out|denied|crash)\b", re.I)
WARN = re.compile(r"\b(?:warning|warn|retry|retrying)\b", re.I)
EVENT = re.compile(r"^\s*\[([a-z0-9_.:-]{1,60})\]", re.I)


def looks_like_log(name, text):
    return (name.lower().endswith(".log") or
            bool(re.search(r"\blogs?\b", name, re.I)) or
            text[:8000].lower().count("[telemetry::event]") >= 2)


def log_report(text):
    lines = text.splitlines()
    if not text.strip():
        raise ValueError("The log contains no text.")
    tags = Counter()
    hits = []
    errors = warnings = 0
    for number, line in enumerate(lines, 1):
        tag = EVENT.match(line)
        if tag:
            tags[tag[1]] += 1
        if ERROR.search(line):
            errors += 1
            level = "Error keyword"
        elif WARN.search(line):
            warnings += 1
            level = "Warning keyword"
        else:
            continue
        if len(hits) < 100:
            hits.append(dict(line=number, level=level, text=line[:500]))
    return dict(log=True, lines=len(lines), errors=errors, warnings=warnings, hits=hits,
                tags=tags.most_common(10), items=[], skipped=0, summaries=[])


def sections(text):
    group = []
    size = 0
    for number, line in enumerate(text.splitlines(), 1):
        for pos in range(0, max(1, len(line)), 4000):
            fragment = line[pos:pos + 4000]
            if group and (len(group) >= 60 or size + len(fragment) > 4000):
                if any(s.strip() for _, s in group):
                    yield group
                group, size = [], 0
            group.append((number, fragment))
            size += len(fragment) + 1
    if any(s.strip() for _, s in group):
        yield group


def document_report(text, reader, writer, progress, cache):
    total = sum(1 for _ in sections(text))
    if not total:
        raise ValueError("The document contains no text.")
    result = dict(items=[], summaries=[], skipped=0, failed=[])
    for i, group in enumerate(sections(text)):
        first, last = group[0][0], group[-1][0]
        label = f"Lines {first}-{last}"
        chunk = "\n".join(s for _, s in group)
        part = cache.setdefault(i, {})
        progress(i, total)
        for key, fn in (("summary", writer), ("tasks", reader)):
            if key in part:
                continue
            try:
                part[key] = fn(chunk)
            except Exception as exc:
                result["failed"].append(f"{label} ({key}): {exc}")
                if i == 0 and not part and len(result["failed"]) == 2:
                    raise ValueError(f"Check local Ollama. {exc}") from exc
        if "summary" in part:
            result["summaries"].append(dict(label=label, text=part["summary"]))
        if "tasks" in part:
            result["skipped"] += part["tasks"]["skipped"]
            for item in part["tasks"]["items"]:
                result["items"].append(dict(item, line=group[item["line"] - 1][0]))
    progress(total, total)
    return result
