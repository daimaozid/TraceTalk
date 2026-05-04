# final_project/evaluate.py
# Evaluate system output by accuracy, precision, f-measure

import sys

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
    return 2 / ((1 / accuracy) + (1/ precision))

# Take cli input

# Check input
if len(sys.argv) < 2:
    print("Usage: python3 evaluate.py <sys_output> <ans_key>")
    sys.exit()

# Open answer key
with open(sys.argv[2]) as ansFile:
    for line in ansFile:
        buf = line.strip().split()
        if len(buf) != 2:
            continue

        # Increment counter
        g_num_ans += 1

        fid, region = buf
        g_ans_dict[region] += 1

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

        # Convert fid to int and check if it's correct
        if int(fid) in g_UCSB_docs_region[region]:
            g_sys_dict_correct[region] += 1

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
