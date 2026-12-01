# Retained-cohort rung resume

Question: can a failed later producer stage retry against the same captured
native cohort without rebuilding or reconfiguring its native image?

The actual scoped full-source attempt failed before reading IR because the
running producer had loaded an older `python -m tools.compiler` invocation.
That direct-script CLI could not import `componentizer` in module mode. A
concurrent workstream's canonical direct-script invocation fix is already in the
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
export, AOT link and matched native workloads remain pending. The maintainer's
fresh 12-GB minimum applies before each likely heavy stage. No kernel runtime
or function call path changes in this step.

Conclusion: the existing producer can retry this captured cohort in place.
The full-image acceptance remains a separate unfinished result.

Resume also reuses the completed `source-tools-built-*/source-state.json` phase record, preserving the compiler binaries captured for that cohort instead of rebuilding them unconditionally. The existing cohort control now refuses any compiler rebuild during resume. Pending preparation receives the actual native BTF callable namespace via existing `native_functions.c` and `--native-symbols`; this prevents compiler-private/no-BTF native roots from becoming independent public entry targets. The BTF reader is independent of the frozen source compiler. It is built only if needed for an older retained cohort. The existing test passes (1, 0.53 s), and the actual reader parsed scoped Native7 successfully using its existing libbpf SDK. No native or Source compilation was replayed by this qualification.

The currently active scoped Source process predates this change and its intentionally stopped parent imported the old rung function. The pending prepare phase must be resumed through current code after real Source completion, preserving the captured compiler and real completion receipt. This change alone does not mutate that running Python function or claim that post-Source handoff occurred.


2026-11-04 retirement status: this is a historical Source7 replay recipe, with
no queued continuation. Its derived outputs have been retired while original
inputs and the recorded witness remain. See the dated retirement and rebuild
record in [current-rungs analysis](../current-rungs/analysis.md); historical
receipts do not establish that deleted outputs are available for resume.
