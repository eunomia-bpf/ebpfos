# Select the first deadline task that is not running

**Question.** Can the unchanged generic loop cut admit Linux
`pick_next_pushable_dl_task`, preserving selection of the first non-running
task while resuming inside its tree successor? This differs from the earlier
`pick_earliest_pushable_dl_task` experiment, which also tests CPU affinity.
Completed WK `084455Z` records this original loop rejection on **838 overlapping
BusyBox paths** and 12,944 compiled callers in the recorded graph. These are
reach counts, not predicted admission gains. [Selection](priority.csv).

**Setup.** Extract one canonical LLVM 18.1.3 leaf, with its real inlined
`rb_next`. Reuse the parser's [C++ backedge cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate native and eBPF four-vCPU KVM guests run 300 private
original-layout task trees: empty, complete balanced trees through 63 nodes,
diagnostic chains, first/middle/last eligible tasks, all-running tasks and
signed nonzero running words. Native original and observation clone match an
independent in-order selection. Checked compiled readers compare every source
read and every pending prefix with that separate native history.

**Result.** Unsplit rejects at instruction 45 after 53 processed instructions.
Both split forms admit, including independent named primitive/group checks,
with the 1,000,000-instruction limit unchanged. All **600 compiled comparisons**
preserve the returned task or NULL, **34,268 ordered reads** and all input
bytes, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 202 / 1,102 | 333 / 25 | 4,556 |
| 16 | 265 / 1,387 | 396 / 33 | 212 |

The one-step form exercises 2,882 candidate advances, 644 left descents and
1,030 parent climbs. Every pending answer remains unpublished; completed and
invalid-control entries leave all storage unchanged. The existing full-width
record occupies 168 bytes; its encoding is unchanged.

**What it teaches.** A candidate search must resume inside the successor walk,
then test the saved successor's `on_cpu` value. Restarting from the cached first
node would revisit busy tasks. A successful selection stops traversal but
still performs the source's volatile task-CPU and queued-state reads; those
400 native reads are retained exactly. The same generic cut handles this
three-loop source without a source visit cap or a new machine operation.

These are private diagnostic forms. Live runqueue/task lifetime, locking,
typed pointer authority and compiled re-entry remain product obligations;
the original WK function is still rejected. The test image is Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Its unchanged verifier/JIT and limits differ in context from WK's current L1
image. No product change or whole-image run.

## Exact compiler shape for U

Use the original leaf's three loop edges; no helper outlining or new machine
operation is needed. In the table, `bb.N` abbreviates the retained block name
`pick_next_pushable_dl_task.bb.N`.

| Phase | Taken edge | Saved source values | Resumption |
|---:|---|---|---|
| 1 | `bb.8` → `bb.2` | The completed successor (`%29` in the retained source) and cross-block inputs | Test that saved node's `on_cpu`; do not restart at the cached first node. |
| 2 | `bb.5` → `bb.5` | The already-read non-NULL left child (`%19`) and enclosing successor state | Read this child's left field and continue the descent. |
| 3 | `bb.7` → `bb.6` | The masked parent (`%24`), after comparing the former current node with the parent's right child | Make that parent current and read its packed parent field; do not repeat the preceding right-child read. |

The unchanged cut stores predecessor PHI values before each pending return and
spills all cross-block values conservatively: fifteen full-width spills in the
168-byte record. Word 4 selects phase 0 (original entry), phases 1/2/3 (the
headers above), or phase 4 (already complete). Word 5 stays unpublished until
the original result path finishes both volatile task reads. Invalid phases
refuse without changes. The sixteen-call wrapper resumes the same record and
returns early on completion; its quantum imposes no source traversal limit.
This shape is a readback of the published run, with no new execution.

[Analysis](analysis.md), [measurements](measurements.csv), [cuts](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv). Raw KVM output is compressed
under `results/proto-deadline-next-20261013-02/`; failed preparation remains
under `-01/` and the selected source/layout record under `-preflight/`.

The already measured [core and RT handoff](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/handoff.md)
answers the other core families and the 8/32/128-entry runtime question.
Compiled close/idle-inspection/reopen totals are **510/1,740/6,620 ns**;
this prototype does not repeat that measurement.

```sh
python3 experiments/proto/archive/loops/deadline-next-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/deadline-next-verified-steps/extract.py --raw results/<fresh-run>
```

The runner can instead consume a retained selected `source.bc.gz` with
`--source`. `--wk-report` selects the retained completed WK report used for
ranking. Fresh extraction checks the configured layouts before removing debug
metadata and unrelated translation-unit assembly. It reads canonical IR,
libbpf and the kernel image in place.
