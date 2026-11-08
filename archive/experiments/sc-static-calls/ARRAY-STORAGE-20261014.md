# Array storage matching

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Normalize nonempty LLVM/BTF array dimensions; retain leaf type and exact extent | 0 established; WK pending | 13 storage controls and 106 import groups pass; no KVM |
| Selected PMU callback-table writer | 0 established | 80 false unresolved stores removed in canonical and WK prepared IR; both bodies unchanged |

| Input | Unresolved stores before | After |
|---|---:|---:|
| Canonical `intel_pmu_init` | 114 | 34 |
| WK `221458` prepared body | 156 | 76 |

[CSV](array-storage-20261014.csv); compressed raw:
`results/sc-array-storage-20261014/evidence.tar.gz`. BTF flattens the cache
arrays to 42 elements; LLVM retains `7 × 3 × 2`. Source identity, callback
fields and unknown producers remain checked. No target set is claimed closed.
The bit-walk candidate adds no gain and is withdrawn. The broader BTF suite
fails its object-inspection checkpoint with both baseline and candidate.

The [completed WK ranking](RETENTION-SYMBOLS-20261013.md) still prioritizes
clock/xattr/wait barriers (842–843 BusyBox, 1,579–1,581 CORE and
14,947–14,955 image roots, overlapping). Latest completed WK: **3,235 admitted /
2,994 closure-complete**, no SC regression. `221458` has +3 compiled originals;
its admission and closure results remain pending. This step runs no image batch.

Publication's CSV whitespace check refused CRLF; LF normalization preserves
all 196 original rows. Compressed reproduction and parsed-row comparison
remain beside the raw evidence. Compiler measurements are unchanged.
