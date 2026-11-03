# Retained-cohort rung resume

Question: can a failed later producer stage retry against the same captured
native cohort without rebuilding or reconfiguring its native image?

The actual scoped full-source attempt failed before reading IR because the
running producer had loaded an older `python -m tools.compiler` invocation.
That direct-script CLI could not import `componentizer` in module mode. A
concurrent lane's canonical direct-script invocation fix is already in the
shared tree. The original error and this retry remain in the raw run.

This change adds optional `resume=False` to the existing `rung.rebuild`.
Resume retains the captured `kernel.config` and uses the existing run-step
receipts for matching successful commands; the failed or changed command is
retried by that same module. Default rebuild behavior is unchanged. There is
no second pipeline, native-image substitution or new validation framework.

The existing source-rebuild control passes (one test), including preserved
configuration and stage resume propagation. The canonical direct compiler
CLI's actual `--help` exits zero. The real retained-cohort retry reused its
native, exporter and inventory receipts and reached the corrected Source
command without a new native build or link. These are lifecycle checks;
no compiled-definition, AOT boot or live-replacement coverage count is claimed.

Limits: the full-source CLI was held before starting workers for the shared
host-link/resource coordination. Actual Source compilation, verifier/JIT
export, AOT link and matched native workloads remain pending. The operator's
fresh 12-GB minimum applies before each likely heavy stage. No kernel runtime
or function call path changes in this step.

Conclusion: the existing producer can retry this captured cohort in place.
The full-image acceptance remains a separate unfinished result.
