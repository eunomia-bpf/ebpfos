# Next XArray entry: preserve fast cursor updates before the real fallback

Question: can the `xas_next_entry` fast scan and its actual `xas_find` fallback become separately verified steps while preserving cursor writes, tagged entries and helper return joins? This is the retained October 13 measurement, completed for publication after reviewing **621 existing prototype READMEs**. Earlier XArray prototypes measure the individual helpers; this one measures the wrapper's fast path and transition into those helpers. No guest is repeated for this publication.

Selection: WK `wk-20261013T140427Z` records this function's own `verifier_limit` rejection on **841 overlapping BusyBox recorded-graph paths**, also present in WK's linked worklist. The canonical definition already has **one pointer argument**, with `max = ULONG_MAX` specialized into its body by the source compiler. The fixture's second frame word is unused by the source; it does not test arbitrary maxima. Original admission/closure gain is zero.

Setup: extract the actual canonical definition and real `xas_find`, `xas_load`, `xas_start` bodies. C++ inlines these three helpers before the existing generic back-edge cut; no helper algorithm is substituted. Native original code retains its uncut body and actual helper calls. A native clone records source accesses and agrees on results and every normalized final input byte. Another KVM guest runs stock-verified/JIT-compiled BPF against that oracle, checking each pending write prefix and final 64-KiB image. Fixture graphs are stable. The private reader reconstructs source words bytewise and does **not** retain the original volatile-word load's concurrency semantics; live RCU/lifetime, volatile access width and simultaneous mutation remain unmeasured. This is a loop/control-flow experiment, not a complete production memory lowering.

Result: **224 native originals / 448 compiled comparisons, zero errors**. Both compiled forms match **143,990 ordered source accesses: 72,084 reads and 71,906 writes**. Cursor writes comprise 34,398 eight-byte index writes, 35,750 one-byte offset writes and 1,758 eight-byte node writes. All pending and complete input images match. Uncut admission rejects at `infinite loop detected at insn 51`, after 189 processed instructions. Step/group independently verify at **1,008/1,071 processed instructions**, unchanged limit **1,000,000**; 719/782 BPF slots and 3,950/4,235 JIT bytes. Four cuts produce **75 words / 600 bytes**, 69 conservative spills, no remaining source loop. Single-step pending totals 17,503; group pending 1,053, maxima 323/20.

Exact transformation for workstream U:

1. Preserve actual layouts: cursor 56 bytes, `xa_index` at 8, `xa_shift` at 16, `xa_sibs` at 17, `xa_offset` at 18, `xa_node` at 24. Node size 576, shift at 0, parent at 8, 64 slots beginning at 40. XArray head is at root + 8. The private fixture places root/cursor at input 16/64, nodes from 1,024 with stride 576. Discover production layouts from IR/BTF; the private scalar record supplies no live pointer authority.
2. Entry captures the cursor, reads its node, and preserves all original fast-path guards: non-node/tagged state, nonzero node shift, or offset not equal to index & 63 goes directly to real `xas_find`. In the fast loop, test the source maximum and offset boundary before loading the next slot. An internal entry also enters the real fallback **before** incrementing cursor offset/index. For an ordinary next entry, perform the one-byte offset increment store and eight-byte index increment store in source order, then return the entry if non-NULL. Only an empty entry takes the fast retry cut.

| Phase | Exact latch → resume header | Required edge copies before pending | Work completed before cut; resumption |
|---:|---|---|---|
| 1 | `xas_next_entry.bb.5` → `xas_next_entry.bb.3` | 13→51, 14→52; exit join 67 also receives the sampled entry | Empty fast slot has already advanced/stored offset and index. Resume boundary tests with saved new values; retain original leaf node word 7 and field addresses 8/10. Do not reload entry state or repeat those stores. |
| 2 | `xas_load.bb.3.i` → `xas_load.bb.1.i` | 37→55; load exit join 56 also receives 37 | Actual descent has sampled the child and stored parent node/current offset. Nonzero node shift continues. Resume by checking the saved tagged child word 55, not restarting `xas_start` or rereading the previous slot. |
| 3 | `xas_find.bb.19.i` → `xas_find.bb.12.i` | 74→59, 50→60, 49→61 | Empty/sibling entry has advanced/stored offset and index using the current node's shift. Resume outer-loop state `(node,index,offset)`, refresh saved index word 72, and enter the inner walk. |
| 4 | `xas_find.bb.15.i` → `xas_find.bb.13.i` | 65→62, 64→63 | Parent ascent or child descent has selected/stored the next node/offset. Cut only on non-NULL next node; NULL takes the original bounds exit. Resume inner walk directly, **retaining outer index word 72** across this cut; do not restart the outer header. |

The full source store sets on the four latches are **13/14/51/52/67**, **37/55/56**, **49/50/59/60/61**, **62/63**. These are record writes, additional to the already completed source cursor writes. They execute before setting phase 1/2/3/4 and returning pending (0). [cut-state.csv](cut-state.csv) and [boundaries.csv](boundaries.csv) give exact edge/store extracts; the generic cut uses no per-function rule.

All words are eight bytes. Original i8 values are zero-extended when saved and truncated on reload; pointer words here are fixture address bits. The conservative record is not minimum storage:

| Word(s) | Actual saved value |
|---|---|
| 0 | Cursor argument |
| 1 | Fixture maximum slot; unused by the already specialized source |
| 2–3 | Unused |
| 4 | Phase 0 entry, 1–4 respective loop headers, 5 complete |
| 5 | Completed entry pointer/tag/NULL; sentinel while pending |
| 6 | Captured cursor pointer |
| 7 | Initial fast-path leaf-node pointer |
| 8 | Fast-path address of cursor offset |
| 9 | Initial fast-path offset byte |
| 10 | Fast-path address of cursor index |
| 11 | Initial fast-path index |
| 12 | Most recently sampled fast-path next entry |
| 13 | Incremented fast-path offset byte |
| 14 | Incremented fast-path index |
| 15 | Fallback address of cursor node |
| 16–17 | Node sampled on fallback entry, pointer and integer representations |
| 18–19 | Fallback index-field address and initial index sample |
| 20 | Cursor-node field address used by `xas_start` preparation |
| 21–23 | Node loaded for `xas_start`, its integer bits, and low-two-bit tag |
| 24 | Root-head field address |
| 25 | Current-node slot address selected by `xas_start` |
| 26 | Entry loaded from the selected root/current slot |
| 27–28 | Head entry on restart path, pointer and integer representations |
| 29 | Restart-path index sample for bounds comparison |
| 30–33 | `xas_load` field addresses: index, cursor shift, node, offset |
| 34 | Integer bits of the current tagged `xas_load` entry |
| 35–36 | Untagged descent-node pointer and sampled node shift byte |
| 37 | Most recently loaded descent child entry |
| 38–39 | Reloaded fallback node and index after the initial load |
| 40 | Offset-field address on the valid-node adjustment path |
| 41 | Offset-field address used by the general search |
| 42–43 | Initial advanced search offset byte and index |
| 44–45 | Parent-ascent offset plus one, and parent-node pointer |
| 46–47 | General-search slot entry, pointer and integer representations |
| 48 | Untagged child-node pointer on descent |
| 49–50 | Offset byte and index after an empty/sibling entry |
| 51–52 | Fast-loop PHIs: offset/index |
| 53 | `xas_start` selected root-head/current-slot address PHI |
| 54 | `xas_start` returned entry PHI |
| 55–56 | `xas_load` current-entry PHI and exit-entry PHI |
| 57–58 | General search's initial index/node PHIs |
| 59–61 | Outer search-loop PHIs: node/index/offset |
| 62–63 | Inner search-loop PHIs: node/offset |
| 64–65 | Parent/child transition PHIs: offset/node |
| 66–67 | Fallback return-entry PHI and wrapper return-entry PHI |
| 68–74 | Generated cross-block reloads of words **52, 51, 55, 58, 60, 63, 62**, respectively |

[saved-values.csv](saved-values.csv) maps each individual word 6–74 to its exact source definition, original width/conversion and PHI incoming edges; [source-values.csv](source-values.csv) gives the complete pre-cut definitions. In particular word 72 must survive phase 4: the inner header resumes without traversing the outer header that supplied its index.

3. Keep real fallback return semantics and final cursor writes. In this configured IR, traversal writes only cursor index/offset/node, preserving all other bytes. When exhausted, retain the original bounds-state publication rather than resetting the iterator to its input state. Preserve special entry bits; the source may return scalar value entries or internal tokens without dereferencing them. Only after the wrapper return join, copy word 67 to word 5, set phase 5 and return complete (1). Pending leaves the result sentinel intact. Done re-entry and phase 99 are executed and change no byte; NULL-state rejection exists but is not executed. The 16-call group adds no total traversal cap; the 32,768-entry diagnostic guard fails on exhaustion.

The 224 cases include height 0/1/2/3 graphs, empty/sparse trees, restart/valid/bounds/NULL/error cursor states, starts 0/1/62/63, slot-63 and next-node boundaries, sparse entries at indices 4,096/4,113, internal token 1,026 and value entry 247. Original fast outcomes: **27 direct returns, 9 internal-entry handoffs, 60 slot-boundary handoffs, 128 non-node handoffs**. Nonzero-shift/offset-mismatch fast guards and index reaching `ULONG_MAX` are present but not exercised. Fixed `ULONG_MAX` is not a varied input. All four phase cuts are exercised: one-step counts 1,881/96/15,121/405; grouped counts 90/0/939/24. Zero phase-2 group returns mean its descent completed inside the 16 calls, not absence of executed source descent.

What it teaches: advancing a fast iterator changes the input seen by its fallback. Finish its cursor writes before a cut, resume the exact inner/outer header, and preserve the outer index when a nested walk resumes independently. A helper-complete experiment must retain the real fallback and all its cut states. The results establish stable-fixture control flow and source effects; live pointer/RCU authority, exact concurrent volatile loads, runtime resumption and whole-call progress remain open.

Compressed raw: `results/proto-xas-next-entry-20261013-preflight/`, `results/proto-xas-next-entry-20261013-01/`, `results/proto-xas-next-entry-20261013-02/`. Preflight first expected an unspecialized two-argument definition and refused the actual one-argument body; its corrected preparation preserves that body. Attempt 01 read the leaf before it existed and ran no guest. Attempt 02's separate KVM pair passes. The publication audit regenerates all nine prior CSVs exactly, reconstructs the initial graphs and every read value, replays every write against full final images, and checks all four cut-store sets without a guest rerun. [Analysis](analysis.md), [audit](audit.csv), [attempts](attempts.csv) retain these scopes. No new native entry/KOperation, product change, verifier/budget change or whole-image batch occurs. Canonical inputs are reused in place; raw remains compressed.

```sh
python3 experiments/proto/archive/loops/xas-next-entry-verified-steps/audit.py --raw results/proto-xas-next-entry-20261013-02
# Optional reproduction in fresh output:
python3 experiments/proto/archive/loops/xas-next-entry-verified-steps/run.py --out results/proto-xas-next-entry-repeat
```
