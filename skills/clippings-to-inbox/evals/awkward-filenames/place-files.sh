#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# Git on macOS composes filenames, so the decomposed (NFD) one is made here.
python3 - <<'PY'
import unicodedata
name = unicodedata.normalize('NFD', '리눅스 톺아보기.md')
open('vault/Clippings/' + name, 'w').write('io\n')
PY
