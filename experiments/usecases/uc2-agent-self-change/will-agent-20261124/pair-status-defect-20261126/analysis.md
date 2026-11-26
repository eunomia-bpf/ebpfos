# Cohort summary status defect

Question: does a failed child arm reach the cohort exit status while all planned
arms and results are retained? Job1793 had two startup failures in windows.csv
but the queue reported Success because switch_pairs returned normally.

The runner now writes both complete tables and then exits1 if any child arm
returned nonzero. Benchmark definitions, workload settings and attempt order
are unchanged. No completed measurement is repeated or relabelled as a pass.

Queued host diagnostic1814 used the actual switch_pairs implementation with
mock child processes and synthetic fixture metrics. It passed all three cases:

| Case | Cohort status | Attempts | Windows | Pairs |
|---|---:|---:|---:|---:|
| all success | 0 | 10 | 10 | 5 |
| final candidate failed | 1 | 10 | 10 | 5 |
| first control failed | 1 | 10 | 10 | 5 |

Initial diagnostic1813 failed because its fixture wrote plain files where the
existing reader requires gzip. The fixture-only correction and that failure
are retained. Raw output remains at the paths in config.json.

Conclusion: failure propagation is covered by the focused host diagnostic.
This is no KVM execution, publication, integrity or performance claim; the
original1793 raw guest failures remain the execution evidence. Running1794
loaded its code before this edit and is unaffected.
