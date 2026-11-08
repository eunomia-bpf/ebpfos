# Typed-store control — LRU executes; NULL destination still admits

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Diagnostic source-derived subobject arguments plus constant fixed-array field branches | **0 WK.** Real canonical `__bpf_lru_node_move_to_free` admits, independently verified global, `processed 68 insns (limit 1000000)`. **Rollout stopped:** NULL-chain writer also admits, `processed 10 insns`; never executed. | **64/64 LRU topology/effect snapshots match** unchanged original canonical IR in a separate native Linux guest. Earlier insertion and `device_is_bound` comparisons retain their own 64/64 results. |

[42 actual follow-up verdicts: 10 admit, 32 reject; one absent-field prerequisite](typed-store-source-views-20261010.csv),
[64 LRU native/BPF snapshot pairs](typed-store-lru-differential-20261010.csv).
Repeated raw controls are actual attempts, not additional functions. The
[initial 41-verdict phase](typed-store-modeled-lifetime-20261010.md) stays separate.

## What changed and ran

The same diagnostic candidate Linux **#2**, base `39766d799e0f`, image SHA
`1fd938cf3f334496eba585e9918a6383bebf237c1473e46f178f8301d1d0872f`,
LLVM **18.1.3**, pahole **1.31**, four-vCPU KVM, canonical configuration and
unchanged limits. No additional verifier/read-analysis changes were made.
Native image SHA `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Native runs separately; no live native object takeover or function substitution.

Stock union walks mark loaded pointers untrusted, the same modifier as expired
RCU pointers. The source-view helper instead appends a typed zero-offset
`list_head *` argument derived from the source's embedded subobject; the caller
passes the original node address. Stock global-call checking validates that
view (`processed 7 insns`) and rejects task/scalar impostors (`processed 2`).
The real writer then reaches its dynamic `counts[]` rejection (`processed 19`).
A diagnostic generic branch expansion emits constant field slots for small
fixed arrays, with the original dynamic block retained as default. Original
source bounds make that fallback unreachable in the verifier; no mask, clamp,
new bound or undefined path is inserted. Its source write table has eleven
known entries and one unresolved fallback store; the unresolved fallback is proved unreachable and not
executed. The complete real writer admits at 68 processed instructions.

This changes the diagnostic physical prototype from four to five arguments;
logical source inputs and storage addresses/layouts stay unchanged. Both
helpers are C++ test preparation, **not integrated compiler rules**. The valid
LRU control executes 64 private source-layout inputs, varying original node
type, rotation, ref/pending flags and CPU. All fourteen list edges, both counts,
rotation, node CPU/type/ref/pending and result match unchanged native IR.
Addresses become topology indices; padding is not compared. This finite
comparison proves neither arbitrary lifetimes nor whole-image admission.

## Decisive counterexample and decision boundary

A final **load-only** guest executes this global's admission check:

```text
R2 = ctx->list; R4 = 0;
R2->prev = R4;             // NULL allowed by this nullable field
R3 = R2->prev;             // stock read yields ptr_list_head(), not maybe-NULL
R3->prev = R2;             // invalid destination, nevertheless admitted
```

The exact trace validates `writer()` independently and says
`processed 10 insns (limit 1000000)`. It records `R3=ptr_list_head()` at the
reload and accepts the following write. The stored value is correctly typed
and the writer owns `list_head.prev`; neither establishes that the loaded
**destination** is non-NULL. This is an admitted invalid-destination program,
not a measured crash: **it was never executed**. The controller exits 3 on
this admission, and the final guest runs no effects. The earlier full matrix
still rejected scalar 7, incompatible/address-space values, missing/other-global
field authority, actual expired RCU/reference and invalid global arguments.
Those required negatives do not cover this newly observed gap.

**Stop:** the candidate does not establish safe typed destination writes.
The operator must decide whether the memory model needs additional generic
nullable-destination/read facts, or explicitly relies on preserved source
validity for ordinary pointer destinations. This control does not authorize
that latter assumption for arbitrary admitted bytecode. No further compiler
binding, narrow contract, kernel rule or gitlink lands while this is unresolved.
Current-task slots, scalar per-CPU writes and whole-DATASEC typing remain open.

## Evidence and reproducibility

Raw retained as `results/u-modeled-store-20261010.tar.gz`, shared with the
initial phase. Its original directory was compressed and byte-verified after
analysis/extract commit `0df18484e` was pushed. Follow-up files:
`views.serial.log`, `source-views.serial.log`, `source-fields.serial.log`,
`null-chain.serial.log` and matching `*-verifier.tar.gz`; exact
`views-source-argv.json`, `field-source-argv.json`, `null-chain-argv.json`;
initial failed and repaired preparation logs; `source-views-summary.json`;
source snapshots and the small `list-fields.o`/field table. Native outputs
are in `native.serial.log` and `summary.json`, linked to the initial analysis.
The final NULL-chain controller differs from the earlier executed controller
only by the added load-only negative. Canonical IR/BTF/images are referenced,
not copied; only selected affected functions were compiled. The diagnostic
kernel patch is exactly reversed; no kernel submodule changes are committed.

[Retirement CSV](typed-store-source-views-retirement-20261010.csv): 115 raw files,
107,312,784 bytes, retained as a 6,886,964-byte archive; SHA256
`028a466c9ac24367855bfe32c4f49926466ef2cadeaad78eac54bc0d47c9efbc`.
Each archived file was checked against its size/hash before deleting the raw
directory. Inactive U kernel/control builds (642,498,488 / 134,289,317 bytes)
were deleted; reproduction rebuilds the diagnostic image from the retained
patch/configuration. No canonical image, IR or BTF was copied or deleted.
