# Options A-F per verified function

Counts of verified functions per option, from retained logs only; no run was made for this record.

Command: `python3 experiments/verified-share-options/count_options.py`

Logs read:
- `experiments/verifier/census-option-reliance-20261122/04-log15/verified-01.csv` (job 1971 verbose replay at log level 15 of the every-tenth sorted sample of census 1802; host reader 1977; raw `/workspaces/store/trees/edit-loop-native/raw/option-use-log15-20261122`)
- `experiments/verifier/census-option-reliance-20261122/{04-isolation-1802,03-filesystems-1899}/summary.json` (`verified_log_levels`)
- `/workspaces/store/trees/edit-loop-native/raw/verified-census-post1100-20261121T153927Z/entries.csv`

Stored log level of verified entries in the censuses:

| Configuration | Verified entries | Log level 0 | Entries with option notes |
|---|---:|---:|---:|
| 04-isolation census 1802 | 20,980 | 20,980 | 0 |
| 03-filesystems census 1899 | 20,539 | 20,539 | 0 |
| post1100 census (job 1101) | 22,099 | 22,099 | 0 |

Option records (verbose log, level 15) exist for 2,089 of the 20,980 verified entries of 04-isolation census 1802 (the every-tenth sample; 9 further sample entries ended with a full 16 MiB log and keep unknown option sets). The frozen verifier emits use notes for A-E only.

| Option | Named in the loaded program | Named in the entry itself |
|---|---:|---:|
| A | 306 | 291 |
| B | 829 | 797 |
| C | 1,529 | 1,484 |
| D | 1,529 | 1,484 |
| E | 247 | 187 |
| F | unrecorded | unrecorded |
| none of A-E | 370 | 402 |

Number of A-E options per function (program / entry):

| Options | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Functions, program | 370 | 144 | 814 | 451 | 235 | 75 |
| Functions, entry | 402 | 155 | 814 | 469 | 192 | 57 |
