"""Small presentation helpers and local search history."""
from __future__ import annotations

import html
import json
import re


def preview_html(text, words=(), length=280):
    """Return escaped, bounded context around the first literal keyword hit."""
    pattern = re.compile("|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)),
                         re.IGNORECASE) if words else None
    text = re.sub(r"\s+", " ", text).strip()
    match = pattern.search(text) if pattern else None
    start = max(0, match.start() - 65) if match else 0
    end = min(len(text), start + length)
    excerpt = text[start:end]
    if pattern:
        parts, previous = [], 0
        for hit in pattern.finditer(excerpt):
            parts += [html.escape(excerpt[previous:hit.start()]),
                      "<mark>" + html.escape(hit.group()) + "</mark>"]
            previous = hit.end()
        parts.append(html.escape(excerpt[previous:]))
        rendered = "".join(parts)
    else:
        rendered = html.escape(excerpt)
    return ("… " if start else "") + rendered + (" …" if end < len(text) else "")


def recent_searches(library, root):
    with library.connect() as db:
        row = db.execute("SELECT value FROM meta WHERE key=?", ("search_history:" + root,)).fetchone()
    if not row:
        return []
    try:
        value = json.loads(row[0])
        return value if isinstance(value, list) else []
    except (TypeError, ValueError):
        return []


def remember_search(library, root, query, mode, suffix, limit):
    if not query.strip():
        return
    record = {"query": query.strip(), "mode": mode, "suffix": suffix, "limit": int(limit)}
    history = [r for r in recent_searches(library, root)
               if (r["query"], r["mode"], r["suffix"]) != (record["query"], mode, suffix)]
    with library.connect() as db:
        db.execute("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)",
                   ("search_history:" + root, json.dumps([record, *history][:8], ensure_ascii=False)))


def filter_bookmarks(rows, query):
    words = query.casefold().split()
    return [r for r in rows if all(w in (r["title"] + " " + r["path"] + " " + r["text"]).casefold()
                                  for w in words)]
