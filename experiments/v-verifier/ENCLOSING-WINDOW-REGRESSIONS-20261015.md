# Preserve checked enclosing windows

| Generic rule / regression group | Size | Advanced | Admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Preserve source-proved enclosing memory windows before nominal member typing | 1 lost member | 1 | 1 | 0 | 4,096 native-C/eBPF matches |
| Other WK regression-frontier controls | 9 | 0 | 0 | 0 | — |

Recovers `min_vruntime_cb_rotate` from WK084851's bounds regression. A closed
source proof already covers240 bytes starting at its embedded rb_node.
The nominal-writer alternative incorrectly narrowed that interface to rb_node.
Keep the existing complete bounded-memory contract and select caller memory
for that contract. Explicit nominal interfaces retain their checked producers;
whole-record writers, escaping addresses and unresolved effects retain their
prior requirements. No source fields, pointer layouts or verifier rules change.

[All ten WK regression-frontier functions](ENCLOSING-WINDOW-REGRESSIONS-20261015.csv)
receive20 paired real KVM loads; nine complete objects stay byte-identical.
The corrected representative pair adds2 loads. Native-marked source units
are read from WK's retained regression archive, not mistaken for final typed
runtime inputs. Same image, source authority and other tools in both arms;
only type selection and its generic diagnostic input selection change.
Five matching-image host windows pass, with eleven unchanged exclusions.
The older enclosing-writer test fails identically in both arms at its stale
pointer_write exclusion; its logs and attempted diagnostic extension remain.

[Costs](ENCLOSING-WINDOW-REGRESSIONS-20261015-costs.csv): root checks1→0;
BPF slots45→95, call sites1→8. Three generated read helpers each retain1
check /3 guard slots (5 total slots per helper). Diagnostic caller checks1→0,
slots11→7. This is a safe bounded-memory recovery with added read-call cost,
not a zero-overhead typed-container solution; cycles remain unmeasured.
[Class-interface differential](ENCLOSING-WINDOW-REGRESSIONS-20261015-differential.csv)
executes the generic enclosing-window writer as native C and admitted BPF in
one KVM guest, comparing returned value and all56 observation bytes for4096
inputs including unsigned wraparound. Fixture checks0. Its toy native BTF
supplies the compilation prototype; the actual unchanged Linux verifier checks
emitted memory accesses. This does not execute the original scheduler callback
or establish compatibility with existing native callers. WK acceptance and
common in-place execution remain pending; remaining losses stay explicit.

Raw `results/v-enclosing-window-regressions-20261015/`: final guest3 triplets,
corrected PoC under poc-corrected/, differential serial/chunk-checked gzip,
frozen sources/tools/commands in checks.tar.gz. ELF c46e44a960b1,
boot88c947901ce9, unchanged215e checker/budgets. An earlier type-only diagnostic
found a caller authority refusal; its textual summary remains but its numbered
raw guest was inadvertently overwritten, so it supplies no accepted result.
Final PoC/frontier/differential evidence is retained completely and separately.
