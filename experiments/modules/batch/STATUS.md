# M3 planner batch, 2026-10-01

- Input: `experiments/p-planner/coverage.tsv` (SHA-256 in raw `inputs.txt`); all 18 char/block/net rows, 11 distinct Linux C files. `null_blk` is absent from this planner list and is not counted.
- Shared build: `.build/kernel-x86_64`; compiler: Ubuntu clang 18.1.3. KVM guest: Linux 7.1.8-00156-gdffaffb6e134-dirty, stock BPF verifier.
- Result: 9/18 rows compiled to diagnostic BPF translation-unit objects; 5/18 source-derived method packages loaded and took over live instances with fault fallback and return to native in KVM. Those five are `null_fops`, `zero_fops`, `full_fops`, `dummy`, and `veth`.
- Incremental cost for this batch: zero new effects, zero arch headers, zero driver implementation lines. Existing source-provider fixtures package and route methods. Arena compat execution supplies isolation, not verification.
- Ranked first failures (candidate rows): `kbuild_identity` 5; `no_component_package` 3; `not_in_shared_build` 1 (`brd`, `CONFIG_BLK_DEV_RAM` unset); `kbuild_config` 1; `arch_io` 1; `bpf_codegen` 1; `arch_header` 1. The row table has the exact candidate and failure.
- A whole-translation-unit compile is a diagnostic. The load and live-takeover columns refer to the existing method packages, and only the five measured fixtures support those claims. `not_run` means no stock-verifier or KVM result for that candidate.
- Raw evidence: `results/m3-batch-20261001/final/`, `results/m3-batch-20261001/final-batch.log`; committed table: `coverage.tsv`.
- Reproduce with `python3 experiments/modules/batch/run.py --run results/<fresh-run> --build .build/kernel-x86_64 --table experiments/modules/batch/coverage.tsv`.
- Next: fix generic Kbuild identity lowering, then automate package discovery for the three compiling `mem.c` classes without packages.
