# Pending verifier states

Question: can the upstream verifier explore beyond the saved pending-state
budget while retaining its checks on deferred memory accesses?

The measured category was labelled `verifier_log_full`, but its retained
failure reports a jump-sequence budget stop. This generic change raises the
existing shared pending-state limit from 32768 to 65536. Ordinary branches
and asynchronous callback pushes use that same constant. Memory, reference,
loop and call checks remain active; source instructions and execution paths
are unchanged.

Setup: [config.json](config.json) records the retained VERIFY2 source,
configuration, Clang/LLD 18 toolchain and before/after image hashes. The
candidate is its preceding provider-contract and resource-rule source plus
this limit change, not the moving shared checkout. Both images receive the
same BPF instructions from the existing budget driver. The valid finite
loop retains unexplored exits past the old budget. An unsafe variant places
a stack read on a deferred exit; an overflow variant exceeds the new budget.
Unsafe and overflow controls are load-only. The retained images and config
are also available in `/workspaces/VERIFIER-inputs/build`.

| Focused check | Result |
| --- | --- |
| Host driver construction and execution guard | Pass |
| Preceding verifier, extended finite loop | Rejects at the old pending-state budget |
| Candidate, identical loop | Verifies and executes with the expected result |
| Candidate, deferred invalid stack read | Rejects the actual access without execution |
| Candidate, overflow loop | Rejects at the new budget without execution |
| Earlier smaller-loop KVM controls | Pass in the retained predecessor run |
| Pre-crash complete shared `make test` with unchanged budget/test changes | Pass |
| Post-restart extended paired KVM and driver unit | Pass |

[Results](results.csv) preserves the actual verdicts and raw paths. The earlier
VERIFY2 full-suite retry failed; it is retained as a failure. The later complete
shared run at `results/pctx-program-context/make-test.log` passed with these
unchanged changes present. The post-restart complete retry is pending in
`results/verify3-pointer-globals/verifier-recovery-make-retry.log`; no passing
verdict is inferred from it. No program decision comes from the host stub.

Limits: a larger worklist can cost more verification time and memory, and a
finite budget still rejects larger explorations. The fixture exercises
ordinary deferred states. Asynchronous callbacks share the constant but have
no new dedicated execution control. This is a focused mechanism result;
whole-image benefit and remaining-class ranking belong to MEASURE.

Conclusion: the larger upstream worklist admits the tested finite loop and
still rejects its delayed invalid access. No whole-image completion or
coverage gain is claimed.
