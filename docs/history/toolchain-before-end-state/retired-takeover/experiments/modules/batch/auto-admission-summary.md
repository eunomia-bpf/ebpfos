# Automated batch admission, 2026-10-02

`admit.py` takes a completed package-only coverage table, discovers its selected generated packages from each row's evidence and frontend, runs the generic KVM admission guest, and writes a new coverage table. It deduplicates grouped packages: six BPF objects represent eight candidate rows. It does not perform a live takeover or infer one from a verifier load.

Against the coherent `f22125085` guest image, all six packages loaded on the stock verifier. The generated 19-row `coverage-auto-admission-final.tsv` has `load=pass` for those eight rows, `load=not_run` for eleven packages that did not build, and `takeover=not_run` throughout. The three open-path boundaries (`loop_ctl_fops`, `memory_fops`, `misc_fops`) remain recorded. Raw command and guest output: `results/m3-batch-auto-admission-final-20261002/`. The earlier live v3 char oracle is separate evidence; the established source-derived live batch count remains 6/19.

Incremental cost: zero new effects, zero arch headers, zero driver-specific code. Arena compat, where used, supplies isolation rather than verification; these loads ran through the guest's stock verifier.
