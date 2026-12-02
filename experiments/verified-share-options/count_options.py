#!/usr/bin/env python3
"""Count, per configuration, how many verified functions rely on options A-F.

Reads only existing retained logs; runs nothing.
  python3 experiments/verified-share-options/count_options.py [CSV_DIRECTORY]
Inputs:
  - experiments/verifier/census-option-reliance-20261122/04-log15/verified-*.csv
    (per verified entry: option notes from the fixed verbose log, level 15, job 1971)
  - the census records' verified_log_levels (1802, 1899) and entries.csv of post1100 (verified entries and their stored log_level).
"""
import collections
import csv
import glob
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = "/workspaces/store/trees/edit-loop-native/raw/"
OPT = "ABCDEF"
LOGGED = "ABCDE"  # the frozen verifier has no option-F use note
RECORD = "experiments/verifier/census-option-reliance-20261122/"
CENSUS = [
    ("04-isolation census 1802", RECORD + "04-isolation-1802/summary.json"),
    ("03-filesystems census 1899", RECORD + "03-filesystems-1899/summary.json"),
    ("post1100 census (job 1101)", RAW + "verified-census-post1100-20261121T153927Z/entries.csv"),
]


def census_levels(path):
    if path.endswith(".json"):
        with open(os.path.join(REPO, path)) as f:
            return collections.Counter(json.load(f)["verified_log_levels"])
    c = collections.Counter()
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "verified":
                c[r["log_level"]] += 1
    return c


def sample_rows():
    d = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(
        REPO, "experiments/verifier/census-option-reliance-20261122/04-log15")
    rows = []
    for p in sorted(glob.glob(os.path.join(d, "verified-*.csv"))):
        with open(p, newline="") as f:
            rows += [r for r in csv.DictReader(f) if r["option_record"] == "complete"]
    return rows


def table(rows, col):
    cnt = collections.Counter()
    dist = collections.Counter()
    none = 0
    for r in rows:
        v = r[col]
        s = set() if v in ("", "no_logged_options") else set(v.split("+"))
        for o in s:
            cnt[o] += 1
        if not s:
            none += 1
        dist[len(s)] += 1
    return cnt, none, dist


def main():
    print("Verified entries per census and stored verifier log level")
    for label, path in CENSUS:
        print("  %-28s %s" % (label, dict(census_levels(path))))
    rows = sample_rows()
    label = sys.argv[1] if len(sys.argv) > 1 else "04-isolation 1802 sample, job 1971"
    print("\nOption records (%s, log level 15): %d verified entries" % (label, len(rows)))
    for col, title in (("observed_program_options", "named use anywhere in the loaded program"),
                       ("observed_entry_options", "named use in the entry itself")):
        cnt, none, dist = table(rows, col)
        print("\n[%s]" % title)
        print("verified entries with a complete record: %d" % len(rows))
        for o in OPT:
            print("  option %s: %s" % (o, cnt[o] if o in LOGGED else "unrecorded (no use note emitted)"))
        print("  none of A-E: %d" % none)
        print("  number of A-E options per function: " + ", ".join("%d: %d" % (k, dist[k]) for k in sorted(dist)))


if __name__ == "__main__":
    sys.exit(main())
