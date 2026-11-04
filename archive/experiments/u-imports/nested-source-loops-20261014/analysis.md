# Independent finite source loops, including nested traversals

| Group | Size | New bodies | New complete KVM loads |
|---|---:|---:|---:|
| Largest U greedy_80 loop group | 71 | **4** | **4** |
| Remaining regression closures | 3 | 0 | 0 |
| Admitted hash controls | 2 | 0; both retained | 0; both retained |

`rb_next`, `rb_prev`, `m_next` and `perf_event_groups_next` now admit with their
real compiled callees. Both arms retain every preceding complete admission in
this comparison. The generic rule preserves complete inner traversals and
source effects; a representative nested scan matches separate native Linux
on all 2,048 executions. WK acceptance and BusyBox-path counts remain pending.

Raw: `results/u-nested-source-loops-20261014/`. The [2,347-row extract](data.csv)
contains all 152 completed paired group loads, changes, host controls and every
native comparison. Original kernel entries are loaded only, never executed.

## Generic compiler rule

The finite-state source rule still requires source progress, nonsynchronization,
ordinary initialized memory and deterministic effects. Each inner natural loop
must have its own complete state proof before an outer loop can be bounded.
Removing the known natural backedges must leave an acyclic traversal; an
irreducible interior cycle refuses because its carried state is not counted.
The outer header values and every fixed writable cell determine its next
transition after the complete child traversals. Repeating that state would
violate the existing source progress promise. Stock numeric iterators cover
the complete source state space, with no early exit or operation allowance.

Plan all bounds before iterator calls change the function's memory attributes.
Lower inner loops first, then their parents. Each loop has independent private
iterator storage, initialized on every original entry and destroyed on each
exit. A sibling or parent without a proof stays in its original form; it no
longer prevents a separately proven loop from being lowered. The aggregate
24-digit selection limit remains a stack/code choice, never a source work cap.

Integral address-space-zero pointer/integer conversions of at most 64 bits are
deterministic state operations. They supply no capability, pointee, non-null
fact or lifetime. Eventual reads retain the existing checked reader contract;
writes through reconstructed addresses still require the existing fixed-cell
proof and ordinary verifier permissions. Other address spaces, externally
changing effects, variable write cells, unknown calls and missing source
promises retain their refusals.

## Matched comparison and execution

The 71-function source group retains its frozen `184705Z` source and other
compiler stages; the five extra roots retain `221458Z`. Both loop compiler arms
use one committed source archive, recorded in `source-head.gz`, with only
`finite_memory_loop_iterators.h` changed in the candidate. All 76 compile,
eleven objects change and all 76 authority tables remain byte-identical.

The recorded `533673dfcfd0` image directory changed during concurrent work.
Its replacement had a different image hash, and `vmlinux` was subsequently
absent. The initial paired compiler run therefore fails BTF parsing and
supplies no verifier outcome. Its commands and failures remain under
`initial-image-change/`; the image search also remains compressed.

The completed comparison uses P's already-published, retained image
`.build/p-binding-target-bulk-20261014/image`, SHA256
`b7928a4c3dfb088c08ea8a8c65cd9ee108feb51c6c9b922111396efc03709e3d`.
Both arms are typed against its actual BTF and loaded on that image. All 76
pairs receive fresh KVM checks; no old-image receipt is reused. LLVM is 18.1.3,
four CPUs and 1 GiB. Source IR, BTF and images are read in place, not copied.
No kernel change or verifier-budget change is part of this step.

Both initial allocator caller attempts time out at 60 seconds. Separate
180-second host-timeout retries complete in about 78 seconds, both rejecting
nullable pointer arithmetic after 877,432 processed instructions. These are
completed fresh receipts; the host timeout changes no verifier limit.

The C fixture has non-affine byte state in an outer loop and a freshly
initialized inner loop on every outer iteration. A separate arithmetic
reference derives the complete accumulated result. Both builds explicitly
use the same Clang finite-loop source promise; production only consumes
promises already present in source IR. Before rejects at the unchanged
8,193-jump limit and executes zero cases. After completes all 2,048 cases,
preserving the result, prefix and adjacent words, matching native Linux in a
separate KVM guest, image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.

Eight new controls cover nested state, fixed writes, variable writes, missing
child/parent promises, nonsynchronization and an unproved interior cycle.
The 33 finite-memory, six independent/sequential, twelve reader, ten periodic,
seven source-count controls and existing callback suite pass. The sequential
controls now require the independently proven loop to lower even when its
sibling refuses; they no longer require blanket whole-function refusal.

## Remaining stops

Both allocator closures still need a proven non-null metadata pointer.
`pcpu_chunk_refresh_hint` rejects its real `pcpu_next_md_free_region` callee's
nullable metadata arithmetic after 877,432 processed instructions in both
arms. The last matching standalone scan rejection remains nullable arithmetic
at 63/60; this step makes no new standalone admission claim.

The three regression closures still stop in `btf_type_skip_modifiers` and
`strcmp`. The modifier helper now gains bounded inner traversals but retains
an unproved outer loop, rejected at 333. The interval-tree entries likewise
retain an unproved loop; `parse_option_str` and `propagate_mount_busy` retain
source-loop failures. `strcspn` advances to the 8,193-jump limit before a named
body check. These remain failures, not closure or body admissions.

No new KOperation or manual annotation. Annotations added: **0**; U total:
**1**. U ran no whole-image batch.
