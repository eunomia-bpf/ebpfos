# Preserve opaque field pointer identity

The existing source/native object-argument walk required a complete matching layout for every loaded pointee, even when the function only compared or forwarded that pointer. An opaque source declaration or an unused pointee layout difference consequently erased the incoming containing record into fixed memory.

The walk now tracks nominal pointer identity separately from access layout. Incoming records still require their complete matching source/native layout. A loaded pointer may retain a matching named target for comparison or forwarding; every GEP, load and store through that target still requires the complete layout. Independently checked callee contracts govern forwarding. This metadata repair grants no non-NULL, trusted, lifetime, byte-span or write capability and changes no LLVM instructions or ordinary call path.

## Production replay

All 19 typed-field roots from the preserved A3 records were compiled and loaded on the matched Native49 image, using the production focused replay and no barrier-removal switches. The baseline is the frozen composed E9 run `20261104T153128Z`; the candidate differs only in the rebuilt type pass. See `config.json` for commands, pinned inputs and raw load receipts, and `results.csv` for every actual tier and next barrier.

| Observed first barrier | Before | After |
| --- | ---: | ---: |
| Scalar field access | 6 | 5 |
| All pointer provenance | 13 | 13 |
| Native sequence | 5 | 5 |
| Native call contract | 1 | 1 |
| Verified | 0 | 0 |

Only `atime_needs_update` changes: `R8 invalid mem access 'scalar'` becomes `R8 invalid mem access 'untrusted_ptr_or_null_'`. Its source `path` record retains its typed identity and required 16-byte extent. The next pointer still needs a legitimate nullability/trust proof. This clears one type-erasure site, not the function's full pointer-provenance barrier; the other 18 actual verdicts are unchanged. All 19 remain trusted. No Native promotions were made.

The preceding 49-parameter replay remains 7 to 6 pointer barriers, with one root clearing its entry barrier and reaching a native memory contract; no additional parameter-group gain is claimed here. The most recent 250-sample E9 remains 3/250 verified. It predates this repair and was not repeated within the six-hour interval.

## Focused verification

The existing read-only argument test passes: six host source/BTF layout controls, five instruction-preservation comparisons, four positive KVM executions and eleven rejected invalid callers. Controls retain opaque and unused differing pointees, accept matching accessed layouts, and refuse changed accessed layouts, changed incoming records and an incomplete native intermediate record. The initial fixture lacked that complete native record and was corrected; its rejection is retained as a negative control, not credited as admission progress.

The final test passed in 11.53 seconds with one marker warning. Shared pytest CLI registration duplicated `--guest`; the frozen conftest was registered once through the existing pytest API, with no framework or production changes. Replay waited for shared memory to recover from 7-8 to 22 GiB before KVM.

Deleted only completed task-owned scratch, reclaiming **46,190,592 allocated bytes**. Input paths, tested SDK/compiler, replay objects and compressed load/test receipts remain. Next work is the typed-field nullability, trust and lifetime barrier exposed here, retaining complete access-layout checks.
