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

# Vectorize input document to calculate cos similarity
def vectorize(inputDict, regionDict):
    result = []
    # TF-IDF of a word in input is set to 0
    # if it's in a region but is not in the input itself

    # For every word in region, check if it's in input
    # If it is, append (input tf-idf, region tf-idf)
    # Else, append (0, region tf-idf)
    for rw in regionDict["wordset"]:
        r_score = regionDict["tf_idf"][rw]
        i_score = 0
        if rw in inputDict["wordset"]:
            i_score = inputDict["tf_idf"][rw]
        result.append((i_score, r_score))

    return result

# Calculate tfidf given a dictionary of word frequencies
# and wordsets to compare to
def calc_tfidf(word_dict, wordset_list):
    # TF
    word_dict["tf"] = {}
    word_dict["tf_idf"] = {}
    total = word_dict["totalcount"]

    # We add 1 inside the log to keep TF non-negative even when wc < total
    for (w, wc) in word_dict["wordcount"].items():
        word_dict["tf"][w] = math.log10(1 + wc / (total + 1))

    # IDF + TF-IDF (computed per-word; previously this loop was nested under
    # the TF loop which caused every word's tf_idf to be overwritten with the
    # last word's IDF, producing nearly identical scores across regions).
    for (w, tf) in word_dict["tf"].items():
        # How many regions a word belongs to
        region_count = 0
        for ws in wordset_list:
            if w in ws:
                region_count += 1

        # Number of regions / regions containing word
        if region_count == 0 or len(g_regions) == region_count:
            idf = 0
        else:
            idf = math.log10(len(g_regions) / region_count)

        word_dict["tf_idf"][w] = tf * idf

# Cosine similarity with TF-IDF
def calc_cos_similarity(vec_pair):
    # Numerator = Dot product of input doc and region
    dp = sum(qi * di for qi, di in vec_pair)

    # Denominator = Magnitude of input times magnitude of region
    mag_input = sum(qi ** 2 for qi, di in vec_pair) ** 0.5
    mag_region = sum(di ** 2 for qi, di in vec_pair) ** 0.5
    mp = mag_input * mag_region

    if mp == 0:
        return 0

    return dp / mp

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
        # TF/TF-IDF (filled in only when classifying as input)
        "tf": {},
        "tf_idf": {},
        "wordset": set(),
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

# Classify a parsed document against the trained regions
def classify_doc(res):
    res["wordset"] = set(res["wordcount"].keys())
    calc_tfidf(res, g_wordset_array)

    region_results = {}
    for r in g_regions.keys():
        vec_pair = vectorize(res, g_regions[r])
        region_results[r] = calc_cos_similarity(vec_pair)

    return region_results

# Parse input files
# Treat them as purely text documents of words
# Calculate a TF-IDF vector and compare cosine similarity
def parse_txt(f):
    res = {
        "wordcount": {},
        "totalcount": 0,
        "tf": {},
        "tf_idf": {},
        "wordset": set()
    }
    wc = res["wordcount"]
    # Get wc and calculate TF
    for line in f:
        for w in line.strip().split():
            res["totalcount"] = res.get("totalcount", 0) + 1
            w = w.lower().strip()
            if w not in g_ignoreWords:
                wc[w] = wc.get(w, 0) + 1

    # Create wordset
    res["wordset"] = set(res["wordcount"].keys())

    # Calculate TF-IDF
    # print(res)
    calc_tfidf(res, g_wordset_array)

    # Vectorize and compare cosine similarity
    region_results = {}
    for r in g_regions.keys():
        vec_pair = vectorize(res, g_regions[r])
        cos_sim = calc_cos_similarity(vec_pair)
        region_results[r] = cos_sim


    return region_results

def clean_res(res, wc_min):
    # Remove all wordcounts below a threshold
    wc = res["wordcount"]
    for w in list(wc):
        if wc[w] <= wc_min:
            del wc[w]

    return res

# Human readable output
def res_output(res):
    # Find the region with highest cosine similarity
    r = max(res, key=res.get)
    print(f"Most likely region: {r}")

# Evaluation output
def res_output_eval(fid, res):
    # Find the region with highest cosine similarity
    r = max(res, key=res.get)
    print(f"{fid} {r}")

# Parse a given file
def parse_file(fpath, ftype, is_input=False):
    global g_errno
    f = fopen(fpath)
    if f is not None:
        match ftype:
            case ".trn":
                res = parse_trn(f)

                res["filename"] = fpath.name

                fid = re.search(r"\d+", fpath.stem)
                res["id"] = int(fid.group())

                if is_input:
                    region_results = classify_doc(res)
                    if all(cs == 0 for cs in region_results.values()):
                        print(f"{res['id']} unknown")
                        g_errno = 1
                    else:
                        res_output_eval(res["id"], region_results)
                else:
                    g_res.append(res)
            case ".cha":
                print("TODO: Implement .cha support")
            case ".info":
                print("TODO: Implement .info (training file) support")
            case _:
                # print(f"Input file: {fpath.name}")
                res = parse_txt(f)
                fid = re.search(r"\d+", fpath.stem)
                fid = int(fid.group())
                # print(res)
                # res_output(res)

                if all(cs == 0 for cs in res.values()):
                    print(f"{fid} unknown")
                    g_errno = 1
                else:
                    res_output_eval(fid, res)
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

# Generate set of words for each region
def region_wordset_init():
    for r in g_regions.keys():
        words = g_regions[r]["wordcount"].keys()
        g_regions[r]["wordset"] = set(words)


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

# Set of words per region
g_wordset_array = []

# List of UCSB docs by region (seq IDs 1..60)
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

# List of CABank docs by region (seq IDs 61..177; mapping derived from
# cabank_cleaned/mapping.txt's state column -> US Census region grouping;
# the seq IDs are assigned by run_cabank.py in alphabetical filename order
# over the 117 cabank docs whose state is known).
g_CABank_docs_region = {
    "west": {
        64, 66, 67, 68, 69, 84, 100, 108,
        111, 114, 125, 126, 135, 143, 147, 148,
        149, 177
    },
    "mid_atlantic": {
        61, 62, 65, 71, 72, 74, 83, 87,
        89, 94, 95, 96, 98, 103, 104, 110,
        112, 116, 119, 120, 121, 122, 123, 124,
        127, 130, 132, 133, 150, 154, 156, 158,
        160, 162, 165, 176
    },
    "new_england": {
        75, 76, 77, 85, 88, 113, 115, 138,
        139, 142
    },
    "south": {
        63, 81, 86, 90, 97, 106, 107, 109,
        145, 146, 155, 157, 159, 174, 175
    },
    "middle": {
        70, 73, 78, 79, 80, 82, 91, 92,
        93, 99, 101, 102, 105, 117, 118, 128,
        129, 131, 134, 136, 137, 140, 141, 144,
        151, 152, 153, 161, 163, 164, 166, 167,
        168, 169, 170, 171, 172, 173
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
    # print(f"Loading {fpath}")

    # Check is directory or not
    if fpath.is_dir():
        for fp in fpath.iterdir():
                g_loadlist.append(fp)
    else:
        g_loadlist.append(fpath)

# Parse training files
for fp in g_trainlist:
    # print(f"Parsing {fp.name}")
    parse_file(fp, fp.suffix)

# Put files into appropriate regions
res_to_region(g_res)

# Create set of words for each region
region_wordset_init()

# Create list of words to check
for r in g_regions.keys():
    g_wordset_array.append(g_regions[r]["wordset"])

# Calculate tfidf scores per region
for r in g_regions.keys():
    calc_tfidf(g_regions[r], g_wordset_array)

# Parse individual input files
for fp in g_flist:
    # print(f"Parsing {fp.name}")
    parse_file(fp, fp.suffix, is_input=True)

# for k in g_regions.keys():
    # print(f"{k} tf: {g_regions[k]["tf_idf"]}")

# visualize(g_res, 10)

#Exit
sys.exit(g_errno)
