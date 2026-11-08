# Checked NULL inputs in cyclic pointer merges

| Generic rule / cause group | Functions checked | Newly admitted | Differential test |
|---|---:|---:|---|
| Exact-pointer NULL guard, retaining all cyclic storage views | 464: all 423 executed writers + 105 indirect roots, overlapping; three change | 0 | Not run; 16 compiler controls pass |

Unknown stores fall **698→692** across 3,380 stores: two in
`__flush_smp_call_function_queue`, one in `down_write`, three in
`folio_add_new_anon_rmap`. All 2,820 pointer identities, 199 indirect-site
field sets and source operands remain identical. The existing compiler suite
passes; the baseline fails the new guarded-data control. No newly closed
target set or admission is claimed. WK acceptance remains pending.

The leading saved cause remains unknown writers: 88 roots, reaching
1,580 CORE / 14,894 image / 853 BusyBox roots. M2's existing graph tool gives
the changed group overlapping source reach 1,576 / 14,856 / 838; independent
reverse traversals agree. [Complete functions, sites and controls](CYCLIC-NULL-SPANS-20261015.csv).

An initial candidate lost a backedge callback view; the corrected rule checks
all retained cyclic views as additional restrictions. Initial failed controls
and the extra-origin diagnostic interrupted without a result are retained.
Compiler base `381499ce4b2a`, LLVM 18.1.3, borrowed WK input `4ba598f642f2`.
No KVM/full run or canonical copies. Compressed raw:
`results/sc-cyclic-null-spans-20261015/evidence.tar.gz`.
