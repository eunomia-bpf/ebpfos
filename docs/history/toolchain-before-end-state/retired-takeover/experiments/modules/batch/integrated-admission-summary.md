# Integrated generated batch and admission, 2026-10-02

`run.py --generated-packages --admit-all` now runs source and package builds,
the available live KVM fixtures, and one generic stock-verifier admission
guest for every built package. It writes one table with all four outcomes;
the admission phase preserves each live takeover result and its first
failure. This is an optional batch workflow and adds no target-specific code.

The full 19-candidate run built eight packages. Six distinct BPF objects
loaded on the stock verifier in real KVM, covering eight candidate rows.
Five rows also took over live instances with fault fallback and return to
native: null, zero, full, dummy and veth. Loop control, memory and misc file
packages loaded but have `takeover=not_run` because their open paths disable
seeking or rebind file operations. The generated null_blk package still stops
at its pointer frame ABI; the source-derived no-storage takeover is separate
earlier evidence.

Ranked first failures for the 14 incomplete rows: C frontend 3; pointer
frame ABI 2; unmapped imports 2; open rebind 2; missing frame adapter 2;
open disables seek 1; arch I/O 1; arch header 1. Incremental cost: zero
effects, zero arch headers, zero driver-specific lines. Arena compat supplies
isolation, not verification; the guest loads used the stock verifier.

Raw inputs, compiler and package logs, three live guest logs and admission
guest log: `results/m3-batch-integrated-admission-20261002/`. Committed table:
`coverage-integrated-admission.tsv`. The package compiler was Ubuntu Clang
18.1.3; the KVM kernel was `7.1.8-00216-g4f7c21d9b5fb`.
