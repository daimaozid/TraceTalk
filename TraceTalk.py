# final_project/TraceTalk.py
import sys
import re
import math
from pathlib import Path
from collections import Counter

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
        "wordcount": dict(),
        # Count of all words in the document not including speakers
        "totalcount": 0,
        # ID of doc
        "filename": "",
        # ID of doc
        "id": -1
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
            res["totalcount"] += 1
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

                fid = re.search(r"\d+", fpath.stem)
                res["id"] = int(fid.group())

                g_res.append(res)
            case ".cha":
                print("TODO: Implement .cha support")
            case ".info":
                print("TODO: Implement .info (training file) support")
            case _:
                print(f"Unsupported file type: {ftype}")
        fclose(f)

# Puts all the results in a list of res into the correct regions
def res_to_region(res_list):
    for r in res_list:
        region = None

        # Find which region the doc belongs to
        for k, s in g_UCSB_docs_region.items():
            if r["id"] in s:
                region = k
                break

        # print(f"Putting {r["filename"]} into {region}")

        # Merge
        merge = Counter(g_regions[region]["wordcount"])
        merge += Counter(r["wordcount"])
        g_regions[region]["wordcount"] = dict(merge)
        g_regions[region]["totalcount"] += r["totalcount"]

def calc_tfidf():
    # TF
    for k in g_regions.keys():
        g_regions[k]["tf"] = {}
        g_regions[k]["tf_idf"] = {}
        total = g_regions[k]["totalcount"]
        for (w, wc) in g_regions[k]["wordcount"].items():
            g_regions[k]["tf"][w] = wc / total

    # IDF
        # Number of regions / regions containing word
        idf = math.log(len(g_regions))
        for (w, tf) in g_regions[k]["tf"].items():
            tf_idf = tf * idf
            g_regions[k]["tf_idf"][w] = tf_idf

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

# List of regions for calculating distributions
g_regions = {
    "west": {},
    "mid_atlantic": {},
    "new_england": {},
    "south": {},
    "middle": {},
}

# List of UCSB docs by region
g_UCSB_docs_region = {
    "west": {
        2, 3, 4, 5, 6, 8, 10, 11, 12, 15, 16, 17, 22, 28, 29, 31,
        32, 36, 38, 41, 42, 43, 47, 48, 52, 53, 55, 56, 58
    },
    "mid_atlantic": {
        14, 18, 19, 20, 25, 26, 27, 30, 35, 39, 44, 45, 54, 59
    },
    "new_england": {
        21, 24, 33, 34, 49, 50, 51
    },
    "south": {
        9, 37, 40, 46, 57, 60
    },
    "middle": {
        1, 7, 13, 23
    },
}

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

# Initialize regions
for r in g_regions.values():
    r["wordcount"] = {}
    r["totalcount"] = 0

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
    # print(f"Parsing {fp.name}")
    parse_file(fp, fp.suffix)

# Put files into appropriate regions
res_to_region(g_res)

calc_tfidf()
for k in g_regions.keys():
    print(f"{k} tf: {g_regions[k]["tf_idf"]}")

# visualize(g_res, 10)

#Exit
sys.exit(g_errno)
