# Strip CA Bank (CallHome) CHAT .cha files to the same *cleaned* line format as
# strip_trn.py output (TRN_cleaned/): one line per main-tier utterance, leading
# SPEAKER: label, timestamps and CHAT-isms removed.
#
# Usage: python3 strip_cabank.py <CABank_folder> <out_folder>   (e.g. cabank_cleaned)

import re
import sys
import os
from pathlib import Path

g_badSounds = {
    "YWN", "TSK", "THROAT", "SNAP", "PAR",
    "VOX", "SWALLOW", "SM", "VO", "ENV",
    "TALK", "FOOTSTEPS", "SNIFF",
}
# Time markers: \x15<ms>_<ms>\x15
RE_TIME = re.compile(r"\x15\d+_\d+\x15")
RE_CHAT_ANN = re.compile(
    r"&=\S*|"  # &=distortion, &=clears:throat, ...
    r"&-\S*|"  # &-uh, &-um
    r"&\+[^\s]*"  # &+s, &+go, ...
)


def clean_cha_surface(text: str) -> str:
    text = RE_TIME.sub(" ", text)
    text = RE_CHAT_ANN.sub(" ", text)
    return text


def clean_word(word: str):
    if word.startswith("(H"):
        return None

    # No trailing H in strip: strip_trn uses XH for SBC; CHAT "How" must keep H
    word = word.strip("()[]{}<>=@0123456789X")
    word = word.strip(".,!?_*@$-=~%")

    if any(w in word for w in g_badSounds):
        return None

    word = "".join(word.split("=")).strip()

    if len(word) > 1 or word.lower() == "a" or word.lower() == "i":
        if not word.isupper():
            word = "".join(c for c in word if c.isalpha() or c == "-" or c == "'")
        return word if word else None
    return None


def strip_utterance_words(line: str) -> list:
    linebuf = []
    for word in line.split():
        w = clean_word(word)
        if w:
            linebuf.append(w)
    return linebuf


def iter_main_tier_lines(path: Path):
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\*([^*:]+):\s*(.*)\s*$", raw)
        if not m:
            continue
        yield m.group(1), m.group(2)


def process_cha(in_path: Path) -> list:
    out = []
    for spk, text in iter_main_tier_lines(in_path):
        text = clean_cha_surface(text)
        if not text or not text.strip():
            continue
        linebuf = strip_utterance_words(text)
        if len(linebuf) > 1:
            label = f"{spk.strip().upper()}:"
            out.append(f"{label} {' '.join(linebuf)}")
    return out


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 strip_cabank.py <CABank_folder> <out_folder>")
        sys.exit(1)
    in_root = Path(sys.argv[1]).resolve()
    out_root = Path(sys.argv[2]).resolve()
    os.makedirs(out_root, exist_ok=True)
    for src in sorted(in_root.glob("*.cha")):
        rel_stem = src.stem
        dest = out_root / f"{rel_stem}_cleaned.trn"
        print(f"Processing: {src.name}")
        lines = process_cha(src)
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            for line in lines:
                f.write(f"{line}\n")
    print(f"Done. Wrote to {out_root}")


if __name__ == "__main__":
    main()
