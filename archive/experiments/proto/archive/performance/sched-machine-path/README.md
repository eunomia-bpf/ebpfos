# Scheduler caller and machine-code paths

Question: which instructions explain the largest reported scheduler gaps, and
which can the compiler remove while preserving every verifier check?

Setup: dump RT's retained 137-original scheduler object and matching Linux
machine code in KVM. Follow original native callers, entry jumps, every
compiled callee and native boundaries. No new timing study. Compare the
original with a generic shared-result / narrow bit-search lowering, then
switch its 135 supported entries together under BusyBox without observers.

Result: CPU counter loops replace two outlined searches per iteration with
one inline TZCNT and reuse its index for the next position. Five pairs share
a scalar result; thirteen helper expressions are proved and rewritten.
Reachable JIT functions fall from 156 to 143, BPF slots 3,829 to 3,531, machine
code 24,581 to 23,263 bytes. All original 137 bodies remain. Both normal load
contexts admit; the two replacement copies switch successfully with 135
bindings and zero observers. All 540 captured entry-jump / JIT-prefix checks
match. No new latency, differential coverage or all-eBPF kernel claim follows.

What it teaches: inspect the full call graph, not just the root's byte count.
The CPU loop roots remain about the same size while two calls and their
entire helper bodies disappear. An empty scheduler hook has only five extra
JIT instructions: its old ~200 ns observer span cannot be hundreds of extra
body instructions. The 64-round arithmetic expansion is real; concurrent RT
and P arithmetic fixes are recorded separately, not repeated here.

[Analysis](analysis.md), [instruction comparison](comparison.csv),
[every original instruction](base-classified.csv),
[every changed instruction](scan-classified.csv), [caller windows](caller-windows.csv),
[native boundaries](native-boundaries.csv), [admissions](admissions.csv),
[entry bytes](entry-code.csv), [RT/U/V/P handoff](handoff.md),
[reproduction](reproduce.md). Raw: `results/proto-sched-machine-path-20261016-01/`.
