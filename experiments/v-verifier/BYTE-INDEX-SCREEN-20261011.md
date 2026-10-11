# Aligned byte indices: candidate withheld

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover aligned byte offsets as integer-array element indices | 0; candidate withheld. `setup_xstate_cache` emits identical instructions and relocations in the scoped host comparison | Not run; no changed executable to test |

The WK `002309` row reports a load-entry map access rejection, with this
body **not independently checked**. The probe starts from WK `020934`'s
already-lowered unit, then runs the existing offset pass and O2 with and
without the candidate; it does not reproduce or replace WK's full pipeline.
LLVM 18.1.3/BPF v3 recovers one of eight byte-indexed addresses. It cannot
establish alignment for the loop-carried sort addresses used by comparator
calls. Both arms emit 277 slots, 2,216 identical bytes in `.init.text`, and
400 identical relocation bytes. The initial empty `.text` comparison was
discarded after inspecting the defining symbol's section.

The adjacent CSV also retains the 121 saved `UNKNOWN` reference-size
diagnostics from WK's completed table. No pointer/write contract, per-CPU
rule or product code changed. The pushed `bad_inode_rename2` repair's full
round recovery still awaits WK's next compiler snapshot.

Raw host diagnostics: `results/v-byte-index-screen-20261011/`, compressed
as `results/v-byte-index-screen-20261011.tar.gz`; `reproduce.py`, compiler
sources/plugins, derived unit, emitted objects, logs and `summary.json`.
Canonical IR/BTF/images remain referenced in place. No KVM run or source
execution occurred. [Key data](BYTE-INDEX-SCREEN-20261011.csv).
