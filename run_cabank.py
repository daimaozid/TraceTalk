# run_cabank.py
# Run TraceTalk on every cabank doc whose location is known (via
# cabank_cleaned/mapping.txt's state column), write predictions to
# CABank_Key.ans with sequential IDs starting at 61, refresh CABank_Key.map,
# and report accuracy / precision / F-measure overall and per region against
# the state-derived ground truth.

import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CABANK_DIR = ROOT / "cabank_cleaned"
TRAIN_DIR = ROOT / "TRN_cleaned"
MAP_FILE = ROOT / "CABank_Key.map"
ANS_FILE = ROOT / "CABank_Key.ans"
MAPPING_FILE = CABANK_DIR / "mapping.txt"

# US Census-based grouping of state codes into TraceTalk's five regions.
# (Aligned with the pre-existing UCSB groupings in TraceTalk.py / evaluate.py.)
STATE_TO_REGION = {
    # West
    "WA": "west", "OR": "west", "CA": "west", "NV": "west",
    "ID": "west", "UT": "west", "AZ": "west", "MT": "west",
    "WY": "west", "CO": "west", "NM": "west", "AK": "west",
    "HI": "west",
    # Mid-Atlantic
    "NY": "mid_atlantic", "NJ": "mid_atlantic", "PA": "mid_atlantic",
    "DE": "mid_atlantic", "MD": "mid_atlantic", "DC": "mid_atlantic",
    # New England
    "ME": "new_england", "NH": "new_england", "VT": "new_england",
    "MA": "new_england", "CT": "new_england", "RI": "new_england",
    # South
    "VA": "south", "WV": "south", "NC": "south", "SC": "south",
    "GA": "south", "FL": "south", "KY": "south", "TN": "south",
    "AL": "south", "MS": "south", "AR": "south", "LA": "south",
    "OK": "south", "TX": "south",
    # Middle (Midwest)
    "OH": "middle", "IN": "middle", "IL": "middle", "MI": "middle",
    "WI": "middle", "MN": "middle", "IA": "middle", "MO": "middle",
    "ND": "middle", "SD": "middle", "NE": "middle", "KS": "middle",
}

REGIONS = ("west", "mid_atlantic", "new_england", "south", "middle")


def load_mapping():
    """cabank_id (str, zero-padded as in mapping.txt) -> state code."""
    state_by_id = {}
    with MAPPING_FILE.open() as f:
        next(f)  # header
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 5:
                continue
            cabank_id, _sex, _age1, _age2, place = parts[:5]
            state_by_id[cabank_id] = place
    return state_by_id


def state_to_region(state):
    return STATE_TO_REGION.get(state.upper())


def build_sample(state_by_id):
    """Return list of (seq_id, cabank_id, filename) tuples (sorted by seq_id).

    Includes every .trn file in cabank_cleaned/ whose cabank_id has a state in
    mapping.txt that maps to one of the five regions, sorted alphabetically by
    filename and assigned sequential IDs starting at 61. Deterministic: the
    set is fully determined by what's in cabank_cleaned/ and mapping.txt.
    """
    def has_truth(cabank_id):
        state = (state_by_id.get(cabank_id)
                 or state_by_id.get(cabank_id.zfill(4)))
        return state is not None and state_to_region(state) is not None

    eligible = sorted(
        p.name for p in CABANK_DIR.glob("*.trn")
        if has_truth(p.name.split("_", 1)[0])
    )
    return [(61 + i, fname.split("_", 1)[0], fname)
            for i, fname in enumerate(eligible)]


def write_map(sample, predictions):
    """Refresh CABank_Key.map with seq, cabank_id, filename, prediction."""
    lines = ["# seq\tcabank_id\tcleaned_filename\tprediction\n"]
    for seq, cabank_id, fname in sample:
        pred = predictions.get(cabank_id, "")
        lines.append(f"{seq}\t{cabank_id}\t{fname}\t{pred}\n")
    MAP_FILE.write_text("".join(lines))


def run_tracetalk(sample):
    """Invoke TraceTalk on every sampled file in one shot.

    Returns dict cabank_id -> predicted region (or 'unknown').
    """
    paths = [str(CABANK_DIR / fname) for _, _, fname in sample]
    cmd = [sys.executable, str(ROOT / "TraceTalk.py"), *paths,
           "-t", str(TRAIN_DIR)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode not in (0, 1):
        # 1 just means at least one doc had no overlap; anything else is fatal.
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"TraceTalk exited with {proc.returncode}")

    predictions = {}
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2:
            continue
        fid, region = parts
        predictions[fid] = region
    return predictions


def cabank_id_lookup(predictions, cabank_id):
    """TraceTalk strips leading zeros (re extracts \\d+ then int()), so a
    cabank_id like "0638" comes back as "638". Try both forms.
    """
    if cabank_id in predictions:
        return predictions[cabank_id]
    stripped = str(int(cabank_id))
    return predictions.get(stripped, "unknown")


def write_predictions(sample, predictions):
    """Write CABank_Key.ans: '<seq> <region>' lines, sorted by seq."""
    lines = []
    for seq, cabank_id, _fname in sorted(sample):
        region = cabank_id_lookup(predictions, cabank_id)
        lines.append(f"{seq} {region}\n")
    ANS_FILE.write_text("".join(lines))


def collect_truth(sample, state_by_id):
    """Build seq_id -> region truth in memory. Returns (truth_dict, skipped).

    The truth is also embedded in TraceTalk.py / evaluate.py via
    g_CABank_docs_region, so no separate truth file is written to disk.
    """
    truth = {}
    skipped = []
    for seq, cabank_id, _fname in sorted(sample):
        # mapping.txt uses a 4-char zero-padded id (e.g. 0638). Try both.
        state = state_by_id.get(cabank_id) or state_by_id.get(cabank_id.zfill(4))
        if state is None:
            skipped.append((seq, cabank_id, "no mapping row"))
            continue
        region = state_to_region(state)
        if region is None:
            skipped.append((seq, cabank_id, f"unmapped state '{state}'"))
            continue
        truth[seq] = region
    return truth, skipped


def evaluate(sample, predictions, state_by_id):
    """Compare predicted regions to the state-derived truth.

    Reports overall accuracy (correct / docs with known truth), per-region
    precision/recall/F1, and the confusion against 'unknown' predictions.
    """
    total_with_truth = 0
    correct = 0
    pred_counts = Counter()
    truth_counts = Counter()
    correct_per_region = Counter()
    confusion = Counter()  # (truth_region, pred_region) -> count
    rows = []
    no_truth_count = 0
    unknown_pred_count = 0

    for seq, cabank_id, fname in sorted(sample):
        pred = cabank_id_lookup(predictions, cabank_id)
        if pred == "unknown":
            unknown_pred_count += 1

        state = state_by_id.get(cabank_id) or state_by_id.get(cabank_id.zfill(4))
        truth = state_to_region(state) if state else None

        if truth is None:
            no_truth_count += 1
            rows.append((seq, cabank_id, fname, state or "-", "-", pred,
                         "no-truth"))
            continue

        total_with_truth += 1
        truth_counts[truth] += 1
        pred_counts[pred] += 1
        confusion[(truth, pred)] += 1
        is_correct = pred == truth
        if is_correct:
            correct += 1
            correct_per_region[truth] += 1
        rows.append((seq, cabank_id, fname, state, truth, pred,
                     "OK" if is_correct else "MISS"))

    print(f"\n=== Per-document results ({len(sample)} docs) ===")
    print(f"{'seq':>4} {'cabank':>6} {'state':>6} {'truth':>13} "
          f"{'pred':>13} status  filename")
    for seq, cabank_id, fname, state, truth, pred, status in rows:
        print(f"{seq:>4} {cabank_id:>6} {state:>6} {truth:>13} "
              f"{pred:>13} {status:>6}  {fname}")

    print("\n=== Summary ===")
    print(f"Sample size              : {len(sample)}")
    print(f"Docs with known truth    : {total_with_truth}")
    print(f"Docs without mapping     : {no_truth_count}")
    print(f"Unknown predictions      : {unknown_pred_count}")
    if total_with_truth:
        accuracy = correct / total_with_truth
        print(f"Overall accuracy         : {correct}/{total_with_truth} = "
              f"{accuracy:.3f}")

    print("\nPer-region precision / recall / F1 (vs known truth):")
    print(f"{'region':>13} {'truth':>6} {'pred':>6} {'TP':>4} "
          f"{'P':>6} {'R':>6} {'F1':>6}")
    for r in REGIONS:
        tp = correct_per_region[r]
        precision = tp / pred_counts[r] if pred_counts[r] else 0.0
        recall = tp / truth_counts[r] if truth_counts[r] else 0.0
        f1 = (2 * precision * recall / (precision + recall)
              if (precision + recall) else 0.0)
        print(f"{r:>13} {truth_counts[r]:>6} {pred_counts[r]:>6} "
              f"{tp:>4} {precision:>6.3f} {recall:>6.3f} {f1:>6.3f}")

    print("\nConfusion matrix (rows=truth, cols=prediction):")
    cols = list(REGIONS) + ["unknown"]
    print(f"{'':>13} " + " ".join(f"{c:>13}" for c in cols))
    for tr in REGIONS:
        row = [confusion.get((tr, pc), 0) for pc in cols]
        print(f"{tr:>13} " + " ".join(f"{v:>13}" for v in row))


def main():
    state_by_id = load_mapping()
    sample = build_sample(state_by_id)
    print(f"Sample size: {len(sample)} docs (seq {sample[0][0]}"
          f"..{sample[-1][0]})")

    predictions = run_tracetalk(sample)
    print(f"TraceTalk returned {len(predictions)} prediction lines")

    write_predictions(sample, predictions)
    write_map(sample, {cid: cabank_id_lookup(predictions, cid)
                       for _, cid, _ in sample})
    _truth, skipped = collect_truth(sample, state_by_id)
    print(f"Wrote {ANS_FILE.name}, refreshed {MAP_FILE.name}")
    if skipped:
        print(f"Note: {len(skipped)} sampled docs had no usable ground truth:")
        for seq, cid, why in skipped:
            print(f"  seq {seq} cabank {cid}: {why}")

    evaluate(sample, predictions, state_by_id)


if __name__ == "__main__":
    main()
