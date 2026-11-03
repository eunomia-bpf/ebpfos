# Receipt-only live measurement

Question: can an unevidenced function-name CSV override the transaction-based live number?

REVIEW-050 remained present at HEAD. Removed the unused `live_replacements` CSV branch and the set-shaped `definition_rows` path. Only per-definition outcomes from the existing transaction receipt readers now reach live counting. Missing receipts remain unknown; native bodies still have live value zero. No repository recipe used the removed field.

The existing independent-arm control now supplies the receipt dictionary and also verifies that an old name-list config cannot establish replacement. Existing native-cause control uses the same dictionary contract. All 19 retained measurement controls and 4 subtests pass (0.36 s).

Replayed the already qualified packed KVM receipts under `results/live-scope/current-rungs/packed-tiers-qualified`: success retains publication and restoration, failed publication stays unknown per resident target, and positively loaded retired init remains nonresident. A failed workload receipt may contain successful publication but its nonzero whole-transaction return code cannot establish live success. This consumer cleanup ran no new guest and makes no real-image total claim. Complete resident-copy attribution and full rung transactions remain required.
