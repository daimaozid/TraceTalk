# final_project/evaluate.py
# Evaluate system output by accuracy, precision, f-measure

import sys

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

# Combined lookup so evaluate.py works for both UCSB (1..60) and
# CABank (61..177) seq IDs against any system output file.
g_docs_region = {r: g_UCSB_docs_region[r] | g_CABank_docs_region[r]
                 for r in g_UCSB_docs_region}

# Dictionaries for sys output and ans key
g_ans_dict = {
    "west": 0,
    "mid_atlantic": 0,
    "new_england": 0,
    "south": 0,
    "middle": 0
}

g_sys_dict = {
    "west": 0,
    "mid_atlantic": 0,
    "new_england": 0,
    "south": 0,
    "middle": 0
}

g_sys_dict_correct = {
    "west": 0,
    "mid_atlantic": 0,
    "new_england": 0,
    "south": 0,
    "middle": 0
}

# Counter for number of answer key/results
g_num_ans = 0
g_num_res = 0

# Results
g_accuracy = 0
g_precision = 0
g_fmeasure = 0

# Helper functions
def calc_accuracy(num_correct, num_results):
    # Correct results / Total num of results
    # E.g. 10 west documents / 60 documents total
    return num_correct / num_results

def calc_precision(num_correct, num_predicted):
    # Correct results / Predicted results
    # E.g. 10 west documents / 15 predicted west
    return num_correct / num_predicted

def calc_fmeasure(accuracy, precision):
    # Harmonic mean of accuracy and precision
    if accuracy == 0 or precision == 0:
        return 0
    return 2 / ((1 / accuracy) + (1/ precision))

# Take cli input

# Check input. The answer key file is optional; when it's omitted, the truth
# counts come from g_docs_region (UCSB + CABank baked into this script).
if len(sys.argv) < 2:
    print("Usage: python3 evaluate.py <sys_output> [<ans_key>]")
    sys.exit()

# Reverse lookup: seq_id -> truth region
g_truth_by_id = {fid: r for r, ids in g_docs_region.items() for fid in ids}

# Open system output
with open(sys.argv[1]) as outFile:
    for line in outFile:

        # Get id and region
        buf = line.strip().split()
        if len(buf) != 2:
            continue

        # Increment counter
        g_num_res += 1

        fid, region = buf
        g_sys_dict[region] += 1

        # Convert fid to int and check if it's correct (works for either
        # UCSB seq IDs 1..60 or CABank seq IDs 61..177)
        if int(fid) in g_docs_region[region]:
            g_sys_dict_correct[region] += 1

# Build truth (key) distribution. If an explicit key file was provided, use it;
# otherwise derive it from g_docs_region for the IDs that appear in the
# system output.
if len(sys.argv) >= 3:
    with open(sys.argv[2]) as ansFile:
        for line in ansFile:
            buf = line.strip().split()
            if len(buf) != 2:
                continue
            g_num_ans += 1
            _fid, region = buf
            g_ans_dict[region] += 1
else:
    with open(sys.argv[1]) as outFile:
        for line in outFile:
            buf = line.strip().split()
            if len(buf) != 2:
                continue
            fid = int(buf[0])
            truth = g_truth_by_id.get(fid)
            if truth is None:
                continue
            g_num_ans += 1
            g_ans_dict[truth] += 1

num_correct = sum(g_sys_dict_correct.values())
g_accuracy = calc_accuracy(num_correct, g_num_ans)
g_precision = calc_precision(num_correct, g_num_res)
g_fmeasure = calc_fmeasure(g_accuracy, g_precision)

# Output
print(f"Length of Key: {g_num_ans}")
print(f"Length of Predictions: {g_num_res}")
print(f"Accuracy: {g_accuracy}")
print(f"Precision: {g_precision}")
print(f"F-Measure: {g_fmeasure}")
print("Regional Breakdown:")
for r in g_ans_dict.keys():
    print(f"{r}:")
    if g_sys_dict[r] == 0:
        print("No results available")
        continue

    accu = calc_accuracy(g_sys_dict_correct[r], g_ans_dict[r])
    prec = calc_precision(g_sys_dict_correct[r], g_sys_dict[r])
    f = calc_fmeasure(accu, prec)
    print(f"A: {accu}")
    print(f"P: {prec}")
    print(f"F: {f}")
