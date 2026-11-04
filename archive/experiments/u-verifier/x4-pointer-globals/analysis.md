# Native pointer-cell types

Question: can reads of native pointer cells retain their real BTF type without
claiming that the target is live, trusted or writable?

The generic rule retains the native BTF variable identity for pointer cells and
homogeneous arrays, including per-CPU cells. A complete aligned read uses the
same pointer decoder as a record field. Bounds cover every possible index;
partial words remain scalar bits. Loaded object and callback pointers are
untrusted and nullable, and their address-space tags survive. The existing
per-CPU helper resolves the cell address without changing its type. The cell's
lifetime supplies no target lifetime. No compiler annotation or run-time
instruction is added. Existing fault-safe reads retain recorded option A.

Setup: [config.json](config.json) names the retained Linux 7.1.8 source and
Clang/LLD 18 build. The guest is the preceding stack-mask image plus this rule,
not a build of the moving shared checkout. Its actual image, configuration,
vmlinux and matched fixture module are retained in
`/workspaces/VERIFIER-inputs/build`. Ordinary Clang 18 BPF inputs load through
libbpf into the actual kernel verifier and JIT in KVM. Positive controls execute
and check their results. Unsafe controls are load-only.

| Focused check | Result |
| --- | --- |
| Actual BTF decoder with qualifiers, nested arrays and pointer target kinds | Pass |
| Record, chained-field, scalar and void target reads | Verified and expected results |
| NULL and invalid target address | Expected branch and existing fault-safe read result |
| Bounded array and resolved per-CPU cell | Verified and expected results |
| Callback presence and NULL callback | Typed nullable values and expected results |
| Scalar fragments | Observation permitted; dereference rejected |
| Pointee write and cell overwrite | Rejected without execution |
| Missing NULL check and unbounded array access | Rejected without execution |
| User and unresolved per-CPU target dereferences | Rejected without execution |
| Loaded value passed to an explicitly trusted argument | Rejected without execution |
| Pre-crash complete shared `make test` with this unchanged rule | Pass |
| Post-restart unit and KVM retry | Pass |

[Results](results.csv) records focused verdicts and timings. Raw logs remain in
`results/verify3-pointer-globals/`. The complete shared suite at
`results/pctx-program-context/make-test.log` passed with these pointer-cell
changes present. A post-restart full retry is pending; it is not a passing
result. The first recovery attempt stopped before tests because pytest and
lit were unavailable in the restarted environment. Earlier harness, Kbuild
and suite interruptions remain in the config and raw output.

The storage fault at 07:38 UTC lost kernel commit `5cbd1dba4e` and emptied its
publication logs. Its uncommitted source edits survived. VERIFIER reran the
actual decoder and KVM checks and recommitted only this rule as
`da49d268c74651cc2ee8c8bf0436da0a93c92043`. Empty logs establish no push result.

Limits: the fixtures demonstrate this generic rule's behavior, not a complete
source function, whole-image gain or program-context parity. MEASURE owns those
comparisons. A typed callback gives no permission to call it. The rule grants
no ownership, reference, target lifetime, trusted pointer or write capability;
it does not resolve arbitrary per-CPU pointers or authorize user-memory reads.
Host decoder tests are diagnostics, not another verifier or a kernel safety
proof. KVM uses the retained candidate; later shared changes are outside that
guest's scope.

Conclusion: native global pointer loads can retain their type while preserving
the target restrictions tested here. The mechanism is ready for integration;
whole-image acceptance remains for MEASURE.
