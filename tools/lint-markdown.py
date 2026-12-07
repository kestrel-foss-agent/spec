#!/usr/bin/env python3
"""Lint likely Markdown rendering mistakes, not writing style."""
from pathlib import Path
import re
import subprocess
import sys

from markdown_it import MarkdownIt


HEADING_TYPO = re.compile(r"^(?:#{2,6}[^#\s]|#{7,}\s+\S)")


def lint(source, parser):
    tokens = parser.parse(source)
    for i, token in enumerate(tokens):
        if token.type == "fence":
            start, end = token.map
            # The parser auto-closes at EOF or at the end of a quote/list.
            # A real closing fence adds one source line, not a body line.
            body_lines = token.content.count("\n") + int(
                bool(token.content) and not token.content.endswith("\n")
            )
            if end - start != body_lines + 2:
                yield start + 1, "unclosed fenced code block"
        if token.type == "paragraph_open":
            inline = tokens[i + 1]
            if HEADING_TYPO.match(inline.content):
                yield token.map[0] + 1, "heading needs 1–6 hashes followed by a space"


def main():
    root = Path(__file__).resolve().parent.parent
    paths = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard", "--", "*.md"]
    ).decode().split("\0")
    parser = MarkdownIt("commonmark").enable("table")
    errors = []
    count = 0
    for name in sorted(set(paths) - {""}):
        path = root / name
        if not path.is_file():
            continue
        count += 1
        for line, msg in lint(path.read_text(encoding="utf-8"), parser):
            errors.append(f"{name}:{line}: {msg}")
    if errors:
        sys.exit("\n".join(errors))
    print(f"Linted {count} Markdown files.")


if __name__ == "__main__":
    main()
