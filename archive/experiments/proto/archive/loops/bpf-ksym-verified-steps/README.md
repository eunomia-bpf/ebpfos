# Verify the actual latched-tree symbol lookup as returning steps

**Question.** Can the existing generic LLVM cut admit `bpf_ksym_find`,
preserving copy-dependent node addresses and full-sequence validation after
both successful and unsuccessful searches? Completed WK `140427Z` records
this loop rejection behind **841 overlapping BusyBox paths**. These counts
do not predict an isolated admission gain. [Selection](priority.csv).

The earlier [native NMI reader](../../../../../../experiments/proto/archive/native-abi/latch-tree-nmi-reader/README.md) measured
interrupted-writer behavior but supplied no BPF compilation, verification or
execution. This prototype answers the distinct compiler question on the
actual extracted Linux function. It does not repeat the NMI experiment.

**Setup.** Select one function from canonical LLVM 18.1.3 IR in place. Its
range comparison is already inlined. Reuse the parser's
[C++ loop cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate native/eBPF four-vCPU KVM guests execute private trees with
0/1/3/7/31/63 symbols, balanced and left/right chains, both tree copies,
inclusive interval boundaries, missing keys, unsigned high-bit queries,
0/1/7 sequence retries and 32-bit sequence wraparound. Odd sequence values
select copy 1 immediately; they do not wait for an even value.

Native runs the original function before and after each scripted update,
plus an observed clone during the update history. Both generations' objects
stay allocated and unchanged. The test writer changes only the sequence and
two root fields immediately before validation reads. An independent tree
lookup/read-history model checks both original snapshots and the complete
observed history. Python orchestrates/reports; C++ transforms LLVM and
controls libbpf. No new KOperation, native-set entry or whole-image run.

**Result.** Unsplit rejects with `infinite loop detected at insn 56` after
**70** processed instructions. Step/group admit independently at **434/497**,
with the **1,000,000** limit unchanged. All **5,184 transformed comparisons**
match **2,592 observed native histories** and **5,184 original native calls**;
**300,044 ordered reads**, complete final inputs and every pending read
prefix match, zero errors. Histories include **564 changed results** and
**1,584 positive tentative answers discarded by failed validation**.
Original WK admission gain remains **zero**. [Measurements](measurements.csv),
[comparisons](cases.csv), [native histories](native-edges.csv).

## Exact compiler shape for U

Cut the two taken backedges **after predecessor PHI stores**:

| Phase | Edge | Saved state and resumption |
|---:|---|---|
| 1 | `bpf_ksym_find.bb.8` → `.bb.1` | The full 32-bit sequence comparison has failed. Retain the original query and phase. Resume by sampling a new sequence, selecting its low-bit tree copy and loading that copy's root. Recompute the candidate; do not publish the failed attempt's positive result. |
| 2 | `bpf_ksym_find.bb.7` → `.bb.3` | The left/right child pointer has been read and checked non-NULL. Save that child, the full sampled sequence, `-24 * copy`, original query and phase. Resume by treating the saved child as current and reading its symbol start. Do not reread the old node's child field or resample the root/sequence. |

The source subtracts `24 * copy` to recover the latch node from the selected
RB node, then subtracts **544** to recover the symbol. Left/right fields are
at RB-node offsets 16/8. `start` and `end` are at symbol offsets 0/8. A query
below start reads only start and the left child; otherwise source reads end
and goes right only when the query is **greater than** end. End is inclusive.
A matching node still reaches sequence validation. Failed validation retries
the entire lookup, including a new root read; checking parity alone is wrong
for these same-parity `+2` changes. Empty roots and missing children validate
the tentative NULL result too.

The unchanged generic record has **20 words/160 bytes**, with fourteen
saved source cells. [saved-state.csv](saved-state.csv) identifies every word
and its emitted stores:

| Words | Values |
|---|---|
| 0 / 4 / 5 | Original query / phase / completed symbol address. Result stays sentinel while pending. |
| 1–3 | Unused source-argument cells. |
| 6 / 7 / 8 | Captured query / full sampled sequence / selected copy. |
| 9 / 10 | Selected root / copy-dependent node displacement. |
| 11 | Current latch-node address. |
| 12 / 13 / 14 | Left-field address / right-field address / already loaded child. |
| 15 / 16 | Current RB-node PHI / selected child-field PHI. |
| 17 / 18 | Tentative candidate PHI / validated return PHI. |
| 19 | Current RB-node cross-block reload. |

Phase 0 captures the query; phases 1/2 resume the corresponding source
headers; phase 3 is complete. Status is pending 0, complete 1, invalid 2.
Done/invalid-phase re-entry changes no bytes. A fixed sixteen-call group
returns pending after sixteen finite steps and sets no search/retry cap.
Native histories recover **6,912 retry and 43,096 descent backedges**, exactly
matching single-step phase counts. Maximum pending returns are 503/31 for
the step/group. [Boundaries](boundaries.csv).

**What it teaches.** Preserve the selected-copy displacement and full
sequence across descent cuts. At a retry cut, reload the selected root and
discard the tentative answer, including positive answers. The existing
generic spill representation is sufficient without refinement.

The original empty assembly statement is a compiler memory barrier with no
machine instruction. Native retains it. On BPF, ordered side-effecting
observation calls retain the tested read order; no new machine operation is
introduced. The native fixture supplies storage for the original 24-byte
`bpf_tree` prefix, with private symbol regions after it. Removing the source
global's initializer resolves fixture double-definition; both native function
bodies remain byte-identical. This is diagnostic data binding, not a product
global rewrite. Checked private reads and scripted updates leave live object
typing, RCU lifetime, actual concurrent/NMI execution and compiled re-entry
open. No product admission or performance claim.

[Short analysis](analysis.md), [attempts](attempts.csv), [native results](native.csv).
Compressed raw: `results/proto-bpf-ksym-20261013-preflight/`, `-01/`, `-02/`.
`-01` stops at the native host link; `-02` completes both guests. Its first
report assertion was repaired from the same retained outputs without rerunning
KVM. Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0;
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing diagnostic verifier/JIT and limits are unchanged; WK uses a
different L1 image. BPF target is LLVM 18.1.3/v3.

```sh
python3 experiments/proto/archive/loops/bpf-ksym-verified-steps/run.py --out results/<fresh-run> --source results/proto-bpf-ksym-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/bpf-ksym-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract the same leaf with the available WK linker;
`--linker` selects its path. Canonical IR, BTF and images are read in place.
