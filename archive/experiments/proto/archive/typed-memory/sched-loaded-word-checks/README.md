# A word bound after loading a CPU-mask pointer

## Question

After the fixed housekeeping table index is checked, can an explicit word
bound admit `housekeeping_test_cpu` without changing its loaded pointer?
The preceding prototype stops at a variable offset into `struct cpumask`.

## Setup

Scan all 778 compiled units from the same 827-original WK062409Z scheduler
cut, compiler `fab7fa73a`, LLVM 18.1.3/BPFv4, image `4523b5a21be1`.
Retain the preceding terminal array checks in both forms. The new C++
[pass](check.cpp) follows real kernel globals, constant field addresses,
pointer loads and conditional selections to identify a complete eight-byte
scalar object. It checks that the logical word index is zero immediately
before the original memory access, then uses the constant element address.

This is layout analysis only. A pointer's RCU tag, NULL alternatives, access
width, alignment and volatility remain unchanged; no pointer fact or write
permission is attached. Unknown layouts, unions, padding, larger objects,
atomic operations and partial accesses remain excluded. The Boolean interface
uses the existing terminal operation on failure, as the preceding diagnostic
does. That is not a production Linux failure/cleanup policy.

Link actual compiled providers and the same diagnostic caller. Load the
affected before/after objects freshly in KVM; retain unchanged-program
witnesses for the remaining census. Canonical IR/BTF/images stay in place.

## Result

**273/827 bodies admit, up from 272: one gain, zero losses.** The gain is
`housekeeping_test_cpu`. Compilation remains 778; 350 bodies reject, 155
remain unexamined and 49 remain uncompiled. The matched reference without
inserted NULL/backedge passes is 150/827; the earlier five-rule 283 census
uses another preparation and remains separate.

The scan adds one guard to one read in one unit. Exactly one linked root
changes. Its fresh control rejects at the expected CPU-mask variable offset
after 40 processed instructions. The transformed program loads completely,
independently checking the original global and caller, at 134 processed
instructions. Both use the unchanged 1,000,000 limit, two functions and
untruncated logs. Thirteen host controls pass.

The original function's ELF body grows **81→82 BPF slots**. The valid path
replaces scaled offset masking and pointer addition with a zero-index branch;
two terminal-operation slots are added on the failure path. This is code
size and instruction attribution, not latency. No source body executes and
no new timing study runs. Earlier KVM fixtures measured 0.313 ns for a NULL
check, 0.625 ns for a global-word check and 0.625–1.875 ns for fixed-array
selection. Those measurements do not price this loaded-pointer policy or a
complete scheduler body. [Recorded cost scopes](prior-check-costs.csv).

[All originals](functions.csv), [counts](counts.csv), [fresh loads](loads.csv),
[controls](controls.csv), [exact BPF instructions](instructions.csv),
[short analysis and handoff for U/V/P/WK](analysis.md).

## What it teaches

A checked table index does not bound the next object reached through a
pointer. Carry its real source layout far enough to insert that next check.
For layout selection, an RCU-tagged pointer and its fallback can describe
the same object. This never permits removing their different lifetime or
pointer checks from the emitted program.

All verifier semantics and limits remain unchanged. The retained image has
the historical 2,048-function cap; these programs use two, below upstream's
256 cap. No product/kernel/verifier/JIT change or real-entry activation is
claimed. Raw: `results/proto-sched-loaded-word-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage prepare --arm before
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage prepare --arm after
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage load --arm before
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/run.py --out results/<fresh> --stage load --arm after
python3 experiments/proto/archive/typed-memory/sched-loaded-word-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `462b082fa`, the completed raw tree was retired
(4,131 files; 259,305,472 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
