#!/usr/bin/env python3
"""
Move Clippings to Inbox

Moves the .md files directly in Clippings/ to inbox/, converting filenames to
kebab-case. Anything else in Clippings/ stays put and is listed in the output.

Kebab-case rules:
- Letters are lowercased, including accented ones; scripts without case are kept
- Punctuation and spaces, ASCII or not (Unicode P*, Z*), and ASCII symbols
  -> hyphens, with two exceptions that carry meaning:
  - "+" stays when attached to a word (C++, C++17, Disney+), but not when it
    joins two words (Kotlin+Spring)
  - "#" after a single letter becomes "-sharp" (C#, F#); a literal "#" would
    break Obsidian links, which read it as the start of a heading
- Full-width forms (｜, Ａ) are treated as their ASCII equivalents
- Digits, emoji and other non-ASCII symbols are kept
- Zero-width spaces and byte order marks are dropped
- Consecutive hyphens collapse; leading/trailing hyphens are stripped
- Output is NFC, so Hangul and accents from decomposed names stay searchable

Usage:
    python move_clippings.py [vault_path]
"""

import re
import shutil
import sys
import unicodedata
from pathlib import Path

# Joiners (U+200D) stay out of this set: they hold emoji sequences together.
INVISIBLE = {'\u200b', '\u2060', '\ufeff'}
FULLWIDTH_TO_ASCII = {cp: cp - 0xFEE0 for cp in range(0xFF01, 0xFF5F)}

# Matched after lowercasing. Only ASCII letters or digits count as a joined word,
# so particles attached to a name (C#으로, Disney+와) don't get in the way.
LETTER_SHARP = re.compile(r'(?<![a-z0-9])([a-z])#(?![a-z])')
ATTACHED_PLUS = re.compile(r'(?<=[^\W_])(?:\+{2,}|\+(?![a-z0-9]))')


def to_kebab_case(name: str) -> str:
    """Convert a filename (without extension) to kebab-case."""
    name = name.translate(FULLWIDTH_TO_ASCII).lower()
    name = unicodedata.normalize('NFC', name)
    name = LETTER_SHARP.sub(r'\1-sharp', name)
    kept_plus = {i for m in ATTACHED_PLUS.finditer(name) for i in range(*m.span())}
    result = []
    for i, ch in enumerate(name):
        if ch in INVISIBLE:
            continue
        if ch.isascii():
            keep = ch.isalnum() or i in kept_plus
        else:
            keep = unicodedata.category(ch)[0] not in 'PZ'
        result.append(ch if keep else '-')
    return re.sub(r'-+', '-', ''.join(result)).strip('-')


def resolve_conflict(dest_dir: Path, stem: str, suffix: str) -> Path:
    """Find a non-conflicting filename by appending -1, -2, etc."""
    candidate = dest_dir / f"{stem}{suffix}"
    n = 1
    while candidate.exists():
        candidate = dest_dir / f"{stem}-{n}{suffix}"
        n += 1
    return candidate


def main():
    vault_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    vault_path = vault_path.resolve()

    clippings_dir = vault_path / 'Clippings'
    if not clippings_dir.is_dir():
        print(f"Error: Clippings directory not found: {clippings_dir}", file=sys.stderr)
        sys.exit(1)

    entries = sorted(p for p in clippings_dir.iterdir() if not p.name.startswith('.'))
    md_files = [p for p in entries if p.is_file() and p.suffix.lower() == '.md']
    others = [p for p in entries if p not in md_files]
    if not md_files:
        print("Error: No .md files found in Clippings/", file=sys.stderr)
        sys.exit(1)

    inbox_dir = vault_path / 'inbox'
    inbox_dir.mkdir(exist_ok=True)

    # Print each move as it happens, and carry on past a failure, so the output
    # always accounts for every file.
    moved = 0
    failed = 0
    for src in md_files:
        try:
            dest = resolve_conflict(inbox_dir, to_kebab_case(src.stem) or 'untitled', '.md')
            shutil.move(str(src), str(dest))
        except OSError as e:
            failed += 1
            print(f"FAILED {src.name}: {e}", file=sys.stderr)
            continue
        moved += 1
        print(f"{src.name}\n  -> {dest.name}")

    print(f"\nMoved {moved} of {len(md_files)} file(s) from Clippings/ to inbox/.")
    if others:
        print("Left in Clippings/ (not .md files):")
        for p in others:
            print(f"  {p.name}{'/' if p.is_dir() else ''}")
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
