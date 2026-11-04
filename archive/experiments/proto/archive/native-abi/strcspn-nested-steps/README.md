# Nested string scans across bounded returns

**Question.** What state must survive a bounded return from Linux `strcspn`,
whose inlined `strchr` restarts the reject-string scan for each input byte?
Does a small faithful step shape load under unchanged stock limits?

**Setup.** Recover only the saved WK `strcspn` unit. Compile its existing
scalar-tail ABI to native x86, isolating its symbol, and compare it in KVM
with an independent byte-set oracle and a hand-written native step function.
Use 46 immutable, allocated, NUL-terminated strings, every ordered pair,
and budgets of one, four and sixteen phase actions. Relocate the 16-byte
scalar cursor after every pending return. In a separate stock KVM guest,
load the unchanged real function as global/static and three BPF step fixtures
over two private 512-byte map buffers. No BPF entry is executed.

**Result.** All 6,348 native comparisons match, across 318,835 pending
returns. Resetting the inner cursor at a pending return causes 1,864 cycles;
retaining it when moving to the next input byte changes 1,341 answers.
Both real-function loads reject with `infinite loop detected at insn 29`.
The three steps admit: 57/60/60 translated slots and 58/550/23,762 processed
instructions, respectively.

**What it teaches.** The reject cursor is retained within a scan and reset
between scans. Input position alone is insufficient. A sentinel's existence
does not give the verifier a numeric ranking relation. A work quantum may
return pending, never a completed prefix. This hand-written fixture does
not establish generic LLVM lowering, kernel string bounds/lifetime, concurrent
mutation semantics, BPF execution or a WK admission gain.

**Raw path.** `results/proto-strcspn-nested-steps-20261011/`, compressed guest
archives, serial logs, original IR, emitted objects and compilation output.
See [analysis](analysis.md) and adjacent CSVs for the measured scope.

Reproduce with `python3 experiments/proto/archive/native-abi/strcspn-nested-steps/run.py --out
results/<fresh-name>` and extract with `python3
experiments/proto/archive/native-abi/strcspn-nested-steps/extract.py --raw results/<fresh-name>`.
The runner reuses the frozen driver from the bitmap prototype, the loader/BTF
reader from the memcmp prototype, and the atomic-OR prototype's KVM transport.
Canonical IR, BTF and images are read in place; no whole-image run is made.
