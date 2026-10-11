# V type-cluster screen

| Rule / screen | Functions newly admitted | Differential test |
|---|---|---|
| BTF prototype sizes: five logical/physical signature mismatches in the 113-name cluster | No rule shipped; buffer extents remain unresolved | Not run |
| Scalar packing for the 42 WK argument-ABI failures | No rule shipped; 40 source interfaces still require over five registers, one fails at a later call, one is a generated auxiliary | Not run |
| Read-only inputs in writing functions | No rule shipped; nine scoped bodies retain output-index, buffer, pointer-store or callee obligations | Not run |

The [90-row CSV](TYPE-CLUSTER-SCREEN-20261011.csv) joins WK's `145603` verdicts
and `175901` compiler rows to named source queries. Thirty argument positives
are reused from the earlier typed-object screen, not new effect proofs.
All four historical V repairs remain admitted in the completed full run.

Raw: `results/v-type-cluster-screen-20261011/diagnostics.tar.gz` (41,726 bytes;
SHA-256 `e8fdb14ef666d18484776626a62f2ef484c35fb06d0e29a4f3018c8033271d18`).
The initial 42-body assertion and reproducer are retained: canonical IR contains
41 of those prepared names. Dumps are diagnostic fragments. No product change,
fixture, KVM load or whole-image run; canonical inputs stayed in place.
