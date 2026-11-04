# First matching propagation flag ends the subtree search

`tree_contains_unbindable` follows the postorder prototype's list. Completed
WK BusyBox coverage records three overlapping paths and a loop-bound failure.
Native-aware admission/ranking is still pending at selection. This ranking
selects the prototype; it does not establish new whole-image admissions.
No whole-image batch was run.

## What ran

`results/proto-mount-unbindable-20261013-preflight/` retains one recursive
extraction from canonical `20261006-2d3e88d9f/linked-ir.bc`, read in place.
The source already inlines `next_mnt` and contains two nested loops. There is
no real callee, assembly, external source store or global to remap. The C++
prototype observes field reads and applies the unchanged generic cut. Native
export calling convention and debug/fentry bindings are adjusted for the
controller without rewriting the Linux flag or traversal instructions.

`results/proto-mount-unbindable-20261013-01/` retains frozen sources, unchanged
cut, LLVM 18.1.3 builds, derived IR/objects, commands and compressed KVM output.
Separate native and compiled guests use four vCPUs, 1 GiB RAM and the existing
#63 dirty Linux image identified in the README and guest command records.
This image differs from pristine upstream and WK's current L1 image. Its
verifier/JIT and budgets are unchanged.

Native runs 600 original and observation-clone calls. Independent recursive
preorder and declared marked nodes check each result and exact visit prefix.
Compiled execution runs 1,200 comparisons at one/sixteen calls per entry.
Both controllers return zero: two forms admit; results, 268,826 ordered reads,
source bytes and every pending prefix match. No native body supplies a compiled
operation. The 312-byte configured mount layout is used unchanged inside
320-byte diagnostic allocation slots.

`results/proto-mount-unbindable-20261013-02/` loads the exact byte-identical
accepted objects on the same image with complete named 64-MiB verifier logs.
Both `mount_unbindable_step` forms and `parser_group_16` verify independently.
This guest does not execute the source.

## What the measurements show

Uncut rejects with `infinite loop detected at insn 50` after 136 processed
instructions and twelve total/peak states. It is unexecuted. One/sixteen-call
forms need 242/305 processed instructions, 20/28 total and peak states, with
the 1,000,000-instruction limit unchanged. Code is 164/227 BPF slots and
839/1,124 JIT bytes. The diagnostic map occupies 366,624 bytes; the saved record
is 136 bytes with eleven conservative spills. Two source loops become zero
remaining loops after their two backedges are cut; no encoding is refined.

The trace parser requires each flag read at private offset 264, never public
offset 48. It follows actual child, sibling and parent reads, independently
recovering 34,515 outer and 15,147 parent backedges. Those counts equal the
single-step phase counts case by case. Every flag-check node stays within the
selected subtree. A positive trace ends at its first matching flag before
reading that node's links; a negative trace visits every selected node once.
The independent recursive model checks their order in the native controller.

185 plans find a match and 375 walk a nonempty subtree to a negative result;
forty NULL inputs perform no reads. All 75 matches at the root read just one
private flag. Parent and sibling objects outside the subtree are deliberately
marked, but remain unvisited. Public-field decoy plans return zero. Across
320 individual-bit plans, only private bit 1 matches, including high-bit
negative-looking flag words that must not create a match.

All 52,505 pending prefixes preserve the native trace, result sentinel and
source bytes. One/sixteen-call forms make 49,662/2,843 pending returns, maximum
1,022/63 per request. Done and invalid-phase entries preserve the entire image
and record. There are no source writes, traversal caps or timing measurements.

## Scope and checks

The README gives U exact taken edges, saved state and resumption. The selected
root stays captured through the nested climb; ancestor flags are not replayed,
and the root comparison happens before following an outside link. This differs
from the earlier mount count, whose late budget failure still requires full
traversal and whose success writes a namespace counter.

Private objects and normalized trace addresses isolate compiler control flow.
They do not establish live mount lifetime, reader locking, caller authority or
compiled runtime entry. No native-set registration, product change, new
KOperation or whole-image gain is claimed. Next distinct candidate:
`find_deepest_state`, pending WK re-ranking.

No compiler/controller build or guest attempt failed. The borrowed unused
parser main's existing non-void-return warning remains retained and uninvoked.
Frozen execution sources match the publication, the generic cut is unchanged,
all scripts parse, and repeated CSV extraction is byte-identical. Expanded
work is removed; compressed evidence remains untracked.

[Measurements](measurements.csv), [boundaries](boundaries.csv),
[native edges](native-edges.csv), [coverage](coverage.csv), [attempts](attempts.csv).
Publication extraction uses `--raw results/proto-mount-unbindable-20261013-01
--retry results/proto-mount-unbindable-20261013-02`. Every CSV is at most 1 MiB.
