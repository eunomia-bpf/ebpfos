# Live measurement receipt joins

Question: can the existing measurement command distinguish actual publication
and restoration from missing same-image transaction evidence, while retaining
an atomic failure without blaming every loaded definition?

Setup: `tools.eval.measure` consumes the existing image-link transaction
receipt, every required component copy, matching guest image and native
workload outputs. The retained controls replay actual KVM receipts from
`results/live-aot-receipts/kvm-qualified/`, produced by the three KVM controls
in commit `e3a20a88e8`; this step starts no new guest or image build.

| Check | Result |
|---|---|
| Existing measurement host controls | 19 pass |
| Successful real transaction receipt | Ordinary entries published and restored |
| Workload-failure real receipt | Ordinary entries restored; failed workload is not measurement acceptance |
| Failed-publication real receipt | Atomic error -91 retained; loaded entries have no completed publication |
| Native and retired-init copies | Original native reason and absent publication evidence retained |
| Missing running definition from selected transaction | Unknown, with missing same-image receipt cause |
| Failed live subprocess with independently complete arm | Complete arm survives; failed arm retains its cause |

`results.csv` is a small per-receipt diagnostic extract, not the six-number
coverage report. An initial replay assertion incorrectly expected native and
retired-init rows to publish; correcting that diagnostic assertion leaves
these rows unpublished, as their original receipts state.

The per-definition CSV adds `live_cause`. Missing required copies, loads,
publication identities and publication records stay unknown. Observed
unpublished and unrestored copies retain their distinct causes. A failed
transaction records its publication and restoration errors; it does not prove
that each member is intrinsically unreplaceable. A nonzero live subprocess
no longer discards all individual arm receipts or reports only runtime failure.

Limits: the source KVM receipts are focused mechanism controls. The passing
startup/hex control and this receipt replay cannot establish the rung-1 or
rung-2 whole-image live-replaceable number. Every required running definition
must join a completed transaction on the matching qualified image and its
native-equal workloads. Missing members keep the total unknown. Frozen design,
metric definitions, denominator and the six reported metrics are unchanged.

Conclusion: the existing measurement path preserves honest unknowns and
per-definition causes. Full real AOT transaction qualification remains pending.
