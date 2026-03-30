# final_project/strip_trn.py

# This script is so hacked together it's not even funny... :(
import sys
import os
from pathlib import Path

# Take command line input
if len(sys.argv) < 3:
    print("Usage: python3 strip_trn.py <input_folder> <output_folder>")
    print("Usage: python3 strip_trn.py <input.trn> <output.trn>")
    sys.exit(1)

# Ex. Format of trn file
# 0.000	1.399	FRAN:	.. (H) Well I went to this church,
# 1.399	2.733		and this is very interest[ing],
# 2.344	3.269	SEAN:	[This is in] Meridia?
# 3.269	4.053	FRAN:	.. (H) Merid[2a2].
# 3.966	4.530	SEAN:	[2Me2]rida.
# 4.530	5.471	FRAN:	[3In the Yuca3]tan.
# 4.530	5.126	SEAN:	[3That's right3].
# 5.471	6.373	FRAN:	And it's lovely.
# 6.373	8.603		(H) The people are % .. sweet and nice,

# Things we don't care about
# Timestamps (first 2 columns)
# Parentheses/Brackets/Braces (We need text inside)
# Any nonstandard punctuation (no %, #, ..., etc)
g_goodPunc = {".", ",", "!", "?", "$", "-"}

#TODO: Add to THIS
g_badSounds = { \
        "YWN", "TSK", "THROAT", "SNAP", "PAR", \
        "VOX", "SWALLOW", "SM", "VO", "ENV", \
        "TALK", "FOOTSTEPS", "SNIFF"
        }
g_outputBuf = []

# Functions for individual files
def strip_file(infileName):
    with open(infileName, errors="ignore") as infile:
        for line in infile:
            linearr = line.strip().split()
            # print(linearr)
            linebuf = []

            #Strip the words
            for word in linearr:

                # trn file specific things
                # Anything that starts with (H
                if word.startswith("(H"):
                    continue

                # Strip parentheses/brackets/braces/angle brackets
                # some other punctuation
                # and numbers and uppercase X and H
                word = word.strip("()[]{}<>=@0123456789XH")

                # Strip punctuation
                word = word.strip(".,!?_*@$-=~%")

                # Sounds
                if any(w in word for w in g_badSounds):
                    continue

                # Split words by = and concat them
                word = "".join(word.split("=")).strip()

                #We only care words that's not one character long
                #Except for "a" and "I"
                if len(word) > 1 or word.lower() == "a" or word.lower() == "i":
                    # Final stage, we only care about the alphabet
                    # section of words
                    # except for words with all caps (SPEAKERS)
                    if not word.isupper():
                        word = "".join(c for c in word if c.isalpha() or c == "-" or c == "'")
                    linebuf.append(word)

            if len(linebuf) > 1:
                g_outputBuf.append(" ".join(linebuf))

def output_file(outfileName):
    with open(outfileName, "w") as outfile:
        for line in g_outputBuf:
            outfile.write(f"{line}\n")

# Open input file/folder
infileName = sys.argv[1]
outfileName = sys.argv[2]

# Check if arguments are files or folders
if (infileName.endswith(".trn") and outfileName.endswith(".trn")):
    # Individual file
    strip_file(infileName)
    output_file(outfileName)
else:
    # Treat as input/output folder
    print(f"Opening folder: {infileName}\n")
    folder = Path(infileName)

    # Create output folder
    os.makedirs(outfileName, exist_ok=True)

    # Go through input folder
    for file in folder.glob("*.trn"):
        print(f"Processing file: {file.name}")
        strip_file(os.path.join(infileName, file.name))
        output_file(os.path.join(outfileName, f"{file.stem}_cleaned.trn"))
        g_outputBuf = []

print(f"Done processing {infileName}. Outputted to {outfileName}.")
