# Select a real 32-bit move for low-word extraction

Question: can the compiler replace the two shifts used to extract a low 32-bit
word with the existing zero-extending BPF MOV32?

Setup: a small C++ LLVM machine pass, four current RT independent scheduler
objects, LLVM 18 BPFv4, native replacement-context verifier/JIT readback, separate
native/BPF scalar execution, and RT's existing direct switch. No timing study.
Canonical IR, BTF and images are read in place. No product or kernel changes.

Result: `cputime_adjust`: 177→170 instructions, 614→580 bytes;
`vruntime_eligible`: 189→176 instructions, 707→656 bytes, two→one spill slots. Two controls are
unchanged. Both scalar forms match 8,192 separate-native records/65,536 full
output words. Four transformed functions switch/update/restore under BusyBox;
all 12 captured entry checks match. They are a subset of RT's then-135,
with no count growth. RT's newer 139-entry switch is separate.

What it teaches: a narrow IR cast alone does not select MOV32 in this LLVM.
Use a genuine 32-bit register write before the normal zero-extension pseudo;
a coalescible COPY alone is insufficient to clear the upper bits. The ordinary
verifier and JIT handle the resulting standard instruction.

[Analysis](analysis.md), [body comparison](selected.csv), [all JIT instructions](instructions.csv),
[machine edits](machine-edits.csv), [all native direct callers](native-callers.csv),
[exact U/V/P/RT shape](handoff.md). Raw:
`results/proto-sched-word-extraction-width-20261016-01/`.

Reproduce: `run.py --out results/<fresh-run> --stage build`, then stages `dump`,
`math --form native/base/move` as three calls, `switch`, `readback`; run
`native_paths.py --out ...` and `report.py --out ...` after execution. At most
two guests concurrently. The borrowed image has its historical 2048-subprogram
cap; no limit changes, and upstream 256-cap replay remains open. Owned `.build` count: 0.

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 owns no `.build` tree.
