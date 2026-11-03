# Receipt-only live measurement

Question: can an unevidenced function-name CSV override the transaction-based live number?

REVIEW-050 remained present at HEAD. Removed the unused `live_replacements` CSV branch and the set-shaped `definition_rows` path. Only per-definition outcomes from the existing transaction receipt readers now reach live counting. Missing receipts remain unknown; native bodies still have live value zero. No repository recipe used the removed field.

The existing independent-arm control now supplies the receipt dictionary and also verifies that an old name-list config cannot establish replacement. Existing native-cause control uses the same dictionary contract. All 19 retained measurement controls and 4 subtests pass (0.36 s).

Replayed the already qualified packed KVM receipts under `results/live-scope/current-rungs/packed-tiers-qualified`: success retains publication and restoration, failed publication stays unknown per resident target, and positively loaded retired init remains nonresident. A failed workload receipt may contain successful publication but its nonzero whole-transaction return code cannot establish live success. This consumer cleanup ran no new guest and makes no real-image total claim. Complete resident-copy attribution and full rung transactions remain required.

The real full Native2 attempt loaded all programs but returned -2 resolving compiler-private `entry_prepare` before publication. The reader now preserves per-copy target-binding errors and unattempted publication separately even when the whole transaction fails. Failed transaction outcomes remain unknown; the live arm status remains failed. The same receipt reader returns the transaction error alongside its outcomes, rather than discarding them through an exception. Image/oracle identity and missing-evidence failures still fail the read.

The extended existing host controls pass 19 tests and 4 subtests (4.83 s). Replayed Scope's actual `binding-qualified/failed-publication/tiers/{binding,tiers}.json.gz` KVM receipts (3 KVM controls passed in 48.52 s): binding error -2 precedes the syscall, while ABI refusal -91 follows a real syscall attempt. The successful earlier target's binding is not publication proof, and later unattempted copies remain unknown. No new measurement total is claimed.

The live capability join no longer forces native-tier definitions to zero. The frozen measurement definition says running definitions, while its eBPF-running metric is explicitly separate; linking also permits staged native program versions. A matching successful replace-and-restore receipt therefore retains its observed capability regardless of initial tier. Missing native receipt evidence remains unknown, and the eBPF-running/native metrics keep their original values. The existing controls verify these distinctions (19 passed, 4 subtests, 0.55 s); no real native-body success or whole-image total is inferred from this host control.
