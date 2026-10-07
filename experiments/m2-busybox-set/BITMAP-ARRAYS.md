# Mixed-width bitmap closure join — 2026-10-07

**72/21,462 configured-image functions confirmed closure-complete (0.3355%).**
U `fb0ab0cc` adds two original source bodies, `bitmap_from_arr32` and
`bitmap_to_arr32`, with the repeated `__bitmap_complement` in one linked
private-buffer program. Successful selections **36→37**, paired cases
**65,600→66,624**, zero differences. Complete subsystem admissions and
concurrent KVM switches remain **0/0**; all-eBPF boot is untested.

## Actual admission and execution

M2 freshly loads the exact producer object in the saved canonical four-vCPU
KVM. Loaded BTF contains the driver and all three source bodies; source/final
closure reachability joins with no external native implementation. Stock
verifier statistics, unchanged budget:

```text
processed 1683 insns (limit 1000000) max_states_per_insn 5 total_states 103 peak_states 100 mark_read 0
```

Object SHA256:
`952d31f886bddb794bd8076637e1d5f98a3f01e1f8b83247ffe570c5dbedaaac`.
LLVM18.1.3. Canonical source/admission image `2d3e88d9f` SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF producer guests use image `e5604910b`, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`;
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The producer reports four JIT subprograms / 2,036 bytes.

The two conversion orders each have 512 cases. The independent
[numeric review](bitmap_array_state_review.py) checks all 34 recorded words
per case using integer prefix replacement, including intermediate and final
results, unchanged destination elements, original source buffers and all
192 final buffer/guard bytes. Lengths cover every value 0–256 bits; the
nonzero destination sentinels make untouched tails observable. All 1,024
native/BPF case records match, with zero numeric discrepancies. These are
archived paired execution results; this join's new execution is canonical
stock admission. No unexecuted differential run is claimed.

## Representation rule and failed controls

The producer's generic C++ LLVM rounded-index rule widens a positive rounded
count before subtracting one. For shifted tails it uses
`floor((q-1)/2^s) = ceil(q/2^s)-1`. Actual caller KnownBits bounds exclude
rounding overflow at every private direct caller; an existing source nonzero
branch dominates the site. Numerical indices, loads/stores and branches
remain unchanged. There is no new guard, source bound, buffer enlargement,
function substitution or verifier modification. Default loop strength
reduction stays enabled. See [the producer's rule and limits](../u-imports/BITMAP-ARRAY-CLOSURES.md).

Two composed program variants remain rejected, **16→18 load-control rows**:

| Variant | First stock failure | Analyzed instructions |
| --- | --- | ---: |
| Original narrow tail index | `R1 unbounded memory access` | 763 |
| Discarded signed-index prototype | `math between map_value pointer and register with unbounded min value is not allowed` | 777 |

Each has 1,024 native cases and zero BPF cases; neither has a paired result.
These are object/context controls, not six additional rejected source
functions. They are preserved in [closure-controls.json](closure-controls.json).

M2 replays original LLVM source selection and rebuilds the C++ write-declaration
extractor against saved raw BTF. Original source bitcode, annotated oracle
bitcode, fixture header, all seven write records and source/final graphs
reproduce exactly. The persistent canonical ELF discrepancy remains; no
fresh denominator or repin uses that overwritten ELF. This replay verifies
source selection and declarations, not a universal compiler soundness proof.

## Closure coverage and switching limits

[IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md) are regenerated from
the current ledger. Only the two checked source bodies newly qualify.
Whole linked caller-context admission is still required for their callers;
no general idiom is declared handled. Candidate envelopes, conditional
coverage, partition measurements and pipe recommendation remain unchanged.

The fixture owns distinct unpublished integer buffers. Arbitrary sizes,
in-place aliases, isolated subobject bounds, shared write authority,
publication/lifetime and concurrency remain unproven. The real subsystem
migration-and-back test still requires a complete admitted subsystem and
compiled discovery/drain/migration/publication/inverse/independent-handover
closures. The switching design and conditional host proofs do not replace
that KVM test.

Raw producer: `results/u-bitmap-array-closures-20261007.tar.gz`.
M2 raw: `results/m2-bitmap-arrays-round-20261007.tar.gz`, retaining paired logs,
exact loaded object, fresh canonical serial/verifier/body records, source
replay commands and projection comparisons, numeric review and regenerated
closure reports. Every compressed payload is read back and hash-compared
before removing own expanded output; producer artifacts are kept. Large
canonical IR/images stay pinned outside results. Removed Python: **0/82**.
