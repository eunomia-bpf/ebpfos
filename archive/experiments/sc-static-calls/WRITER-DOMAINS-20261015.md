# Executed call barriers and source domains

| Group / check | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Leading unknown-writer barrier | 88 roots; reach 1,580 CORE / 14,894 image | 0 | Not run |
| Matching-descriptor source check | 464 functions: 423 executed writers + 105 indirect roots, overlapping | 0 | Source comparison only |
| Unresolved container declarations | 39 declarations in 11 functions | 0 | No lowering |

The matching descriptor lets existing rules classify 64 stores as data and one
as scoped unknown: **692→627 unknown** across 3,380 stores. This corrects
diagnostic context, not compiler behavior. All 2,820 pointer identities,
199 indirect-site field sets and operands stay identical; all 464 bodies verify
after analysis cleanup. Formal inputs account for 255 remaining stores.

Native inode IDs43313/43314 have identical complete graphs (1,211 compared
pairs), but their container view is absent. An alias repair must retain both
records' producers and erased storage. Six composed offsets already have views.

M2 ranks all 2,189 indirect bodies, 1,005 fields and 363 static bindings;
12 reverse checks agree. [Complete ranking/sites and failed diagnostics](WRITER-DOMAINS-20261015.csv).
WK221552: **704 compiled /91 admitted /78 closure-complete**; two V-owned
admission losses, none SC. Next WK includes8ab67c2ba; acceptance pending.
No product change, KVM/full run or canonical copies.

Compiler8ab67c2ba, LLVM18.1.3; prepared4ba598f642f2, descriptor7ce3db9fac9d.
Compressed raw: `results/sc-writer-origins-20261015/evidence.tar.gz`.
