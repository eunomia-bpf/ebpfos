# Options A-F per verified function

Counts of verified functions per option, from retained logs only.

Command: `python3 experiments/verified-share-options/count_options.py [CSV_DIRECTORY]`

Logs read:
- `/workspaces/store/trees/edit-loop-native/raw/option-use-filesystems-log15-20261202/options/03-filesystems-1899/verified-01.csv` (job 3435; replay script commit `485660bfff`)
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

| Configuration | Sample | Complete | Exporter verified | Rejected | Load infrastructure | Incomplete | Jobs | Script commit |
|---|---:|---:|---:|---:|---:|---:|---|---|
| 04-isolation | 2,098 | 2,089 | 2,098 | 0 | 0 | 9 | 1971, 1977 | 5fea444705 |
| 03-filesystems | 2,054 | 1,985 | 1,991 | 24 | 37 | 8 | 3435 | 485660bfff |

Option counts among complete records (loaded program / entry):

| Configuration | A | B | C | D | E | none of A-E |
|---|---:|---:|---:|---:|---:|---:|
| 04-isolation | 306 / 291 | 829 / 797 | 1,529 / 1,484 | 1,529 / 1,484 | 247 / 187 | 370 / 402 |
| 03-filesystems | 322 / 303 | 767 / 736 | 1,444 / 1,391 | 1,444 / 1,391 | 215 / 170 | 370 / 408 |

F: unrecorded.

Number of A-E options per function (loaded program / entry):

| Configuration | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| 04-isolation | 370 / 402 | 144 / 155 | 814 / 814 | 451 / 469 | 235 / 192 | 75 / 57 |
| 03-filesystems | 370 / 408 | 125 / 137 | 765 / 759 | 428 / 438 | 232 / 193 | 65 / 50 |
