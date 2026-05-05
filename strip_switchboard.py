# Strip MS'98 words from Switchboard Penn alignment (*-penn.text) files.
# Writes cleaned utterances as .trn (same line-level idea as strip_trn.py).

import os
import sys
from pathlib import Path

if len(sys.argv) < 3:
    print("Usage: python3 strip_switchboard.py <input_folder> <output_folder>")
    print("Usage: python3 strip_switchboard.py <input-penn.text> <output.trn>")
    sys.exit(1)

g_badSounds = {
    "YWN", "TSK", "THROAT", "SNAP", "PAR",
    "VOX", "SWALLOW", "SM", "VO", "ENV",
    "TALK", "FOOTSTEPS", "SNIFF",
}


def clean_token(word):
    """Apply strip_trn-style cleaning to one whitespace token."""
    if word.startswith("(H"):
        return None

    word = word.strip("()[]{}<>=@0123456789XH")
    word = word.strip(".,!?_*@$-=~%")

    if any(w in word for w in g_badSounds):
        return None

    word = "".join(word.split("=")).strip()

    if len(word) > 1 or word.lower() == "a" or word.lower() == "i":
        if not word.isupper():
            word = "".join(c for c in word if c.isalpha() or c == "-" or c == "'")
        return word if word else None
    return None


def clean_ms98_line(ms98):
    """Split MS98 column on whitespace; return list of cleaned word strings."""
    out = []
    for word in ms98.split():
        w = clean_token(word)
        if w:
            out.append(w)
    return out


def is_skipped_ms98(ms98):
    if not ms98 or ms98 in ("---", "+++"):
        return True
    # Non-lexical / event tokens
    if ms98.startswith("[") and ms98.endswith("]"):
        return True
    return False


def iter_penn_rows(path):
    with open(path, errors="ignore") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.startswith("sw"):
                continue
            parts = line.split("\t")
            if len(parts) < 7:
                continue
            utt_id = parts[0]
            ms98 = parts[6].strip()
            yield utt_id, ms98


def strip_penn_file(in_path, lines_out):
    """Append cleaned text lines (one per utterance) to lines_out."""
    current_utt = None
    buf = []

    for utt_id, ms98 in iter_penn_rows(in_path):
        if is_skipped_ms98(ms98):
            continue
        if current_utt != utt_id:
            if buf and len(buf) > 1:
                lines_out.append(" ".join(buf))
            buf = []
            current_utt = utt_id
        buf.extend(clean_ms98_line(ms98))

    if buf and len(buf) > 1:
        lines_out.append(" ".join(buf))


def write_lines(path, lines):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        for line in lines:
            f.write(f"{line}\n")


def penn_glob(root: Path):
    yield from root.rglob("*-penn.text")


in_arg = sys.argv[1]
out_arg = sys.argv[2]
in_path = Path(in_arg)

# Single file: *-penn.text -> one .trn (input must be a file; output must end in .trn)
if in_path.is_file() and out_arg.endswith(".trn"):
    lines = []
    strip_penn_file(in_arg, lines)
    write_lines(out_arg, lines)
else:
    in_root = in_path.resolve()
    out_root = Path(out_arg).resolve()
    for src in sorted(penn_glob(in_root)):
        rel = src.relative_to(in_root)
        dest = (out_root / rel).with_name(f"{src.stem}_cleaned.trn")
        print(f"Processing: {src}")
        lines = []
        strip_penn_file(src, lines)
        write_lines(str(dest), lines)

print(f"Done processing {in_arg}. Outputted to {out_arg}.")
