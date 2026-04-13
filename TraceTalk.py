# final_project/TraceTalk.py
import sys
from pathlib import Path

###HELPERS###

# Open file
def fopen(fpath):
    try:
        f = fpath.open()
    except FileNotFoundError:
        print(f"Error: {fpath} not found.", file=sys.stderr)
    except PermissionError:
        print(f"Error: No permission to open {fpath}.", file=sys.stderr)
    return f

# Close file and clean up
def fclose(f):
    f.close()

# Parse .trn files
def parse_trn(f):

    # Result dictionary to return
    res = {
        # Set of speakers
        "speakers": set(),
        # Dictionary of non-ignored words and their counts
        "wordcount": dict()
    }

    for line in f:
        split_line = line.split(":", 1)

        # Split by SPEAKER: Line
        # We treat the first item in a line with colon as speaker
        if len(split_line) > 1:
            res["speakers"].add(split_line[0].strip().lower())

        # Whatever left is the line
        text = split_line[-1]

        # Increment wordcount
        words = text.split()
        wc = res["wordcount"]

        for w in words:
            w = w.lower().strip()
            if w not in g_ignoreWords:
                wc[w] = wc.get(w, 0) + 1

    return res

def clean_res(res, wc_min):
    # Remove all wordcounts below a threshold
    wc = res["wordcount"]
    for w in list(wc):
        if wc[w] <= wc_min:
            del wc[w]

    return res

# Parse a given file
def parse_file(fpath, ftype):
    f = fopen(fp)
    if f is not None:
        match ftype:
            case ".trn":
                # res = clean_res(parse_trn(f), 1)
                res = parse_trn(f)
                res["filename"] = fpath.name
                g_res.append(res)
            case ".cha":
                print("TODO: Implement .cha support")
            case ".info":
                print("TODO: Implement .info (training file) support")
            case _:
                print(f"Unsupported file type: {ftype}")
        fclose(f)

# Generate histogram of wc
def histogram(res, top_n):
    c = 0
    wc = res["wordcount"]
    for w, n in sorted(wc.items(), key=lambda w: w[1], reverse=True):
        if c >= top_n:
            break
        # Output
        print(w, n)
        for x in range(n):
            print("|", end="")

        # Newline
        print()

        c += 1

# Visualize results per file
def visualize(res_list, top_n):
    for res in res_list:
        print(f"File: {res["filename"]}")
        print(f"Speakers: {res["speakers"]}")
        print("Histogram (Top 10 Most Frequent Words):")
        histogram(res, top_n)

###MAIN###
# Setup

# List of filepaths to evaluate
g_flist = []

# List of filepaths to use as training
g_trainlist = []

# List of objects containing info from parsed files
g_res = []

# Common words to ignore
g_ignoreWords = []

# Errno to return
# 0 = Normal exit
# 1 = Non-fatal errors (e.g. a file can't be opened)
# 2 = Fatal errors
g_errno = 0

# Check input
if len(sys.argv) < 2 or "-t" not in sys.argv:
    g_errno = 2
    print("Usage: python3 TraceTalk.py <input files> -t <training files>")
    sys.exit(g_errno)

# Open ignore_words.txt
with open("ignore_words.txt") as ignoreFile:
    for word in ignoreFile:
        g_ignoreWords.append(word.lower().strip())
g_ignoreWords = set(g_ignoreWords)

# Load files/folders given
g_loadlist = g_flist
for i in range(1, len(sys.argv)):

    # Check for flags
    arg = sys.argv[i]
    match arg:
        case "-t":
            g_loadlist = g_trainlist
            continue

    fpath = Path(arg)
    print(f"Loading {fpath}")

    # Check is directory or not
    if fpath.is_dir():
        for fp in fpath.iterdir():
                g_loadlist.append(fp)
    else:
        g_loadlist.append(fpath)

# Parse individual files
for fp in g_flist:
    print(f"Parsing {fp.name}")
    parse_file(fp, fp.suffix)

# print(g_res)

visualize(g_res, 10)

#Exit
sys.exit(g_errno)
