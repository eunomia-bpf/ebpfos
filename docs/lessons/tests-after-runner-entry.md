# New test definitions appeared after the test runner started

A source file can contain the intended tests while its normal execution never collects them. A green result with an unchanged test count can hide this mistake.

## What happened

The October31 named-argument ABI check encountered a missing temporary launcher: shell redirection created an empty replacement script, which exited successfully without running a test. No execution claim used that result. The corrected launcher explicitly invokes the existing configured guest test; `results/verifier-named32/kvm.log` is empty and supplies no evidence, while the final `kvm-linked.log` records the actual test entry. Retain this distinction when recreating node-local scratch after cleanup.

On 2026-09-22 [commit 3ac745c0](https://github.com/eunomia-bpf/ebpfos/commit/3ac745c0) records four new continuation-byte mutation tests appended after unittest.main(). They were defined too late for collection: the suite still ran 18 tests. Moving them before the entrypoint produced 22 and caught the deliberately weakened guards. Separately [commit 894b237e](https://github.com/eunomia-bpf/ebpfos/commit/894b237e) found a text test matching a refusal message inside a comment; replacing it with an AST call check caught the missing refusal.

The complete September 22 [894b237e patch and 108-line fixture](https://github.com/eunomia-bpf/ebpfos/commit/894b237ee8f2a9f7b33c5fcaaa11f89b4591b6a0) locates an AST `Call` whose function is `fail` and whose first constant argument is the exact UART refusal. It requires that node's line to precede the sole workload verdict inside the selected branch. It also checks exception-handler text, excludes donor PID fields from that branch, checks textual refusal order after `query-status`, and excludes QEMU exit-code lookups. The body reports three separate negative controls: an added PID, the commented-out UART refusal and a verdict in an exception handler. Those attributed outcomes were not rerun in this audit.

The preceding [01201f61 fixture](https://github.com/eunomia-bpf/ebpfos/blob/01201f611d9e8a596bdb1e65863c0c89132051af/tests/selfhost-successor-publication-monitor/test_oracle_scope_separation.py) found oracle dictionaries through their AST but still checked the UART refusal by source text and textual order. The next commit's comment-matching correction improved that specific check. Neither fixture drives QMP, executes the workload path or records a guest result. The [publication/workload lesson](publication-workload-oracle.md) owns the separate mistaken success claim.

## Root cause

Test declaration/collection order and a text-only observation failed to exercise the intended live control flow. Both defects are directly documented; the security semantics of the retired continuation record are not endorsed here.

Inference from the [new AST and line checks](https://github.com/eunomia-bpf/ebpfos/blob/894b237ee8f2a9f7b33c5fcaaa11f89b4591b6a0/tests/selfhost-successor-publication-monitor/test_no_workload_success_conversion.py): a call node and its earlier source line prove neither reachability nor that every path to the verdict passes through the refusal. A call under an impossible condition can still exist in the AST; textual order is not control-flow dominance. The repair catches the reported comment mutation without becoming a proof of all monitor paths.

## Options and trade-offs

Counting source methods is cheap but does not establish collection. Executing the normal runner and a focused negative mutation costs modest test effort and catches real observed bugs. Reimplementing every product predicate in tests can merely repeat its mistake. These are orchestration checks, not Linux, stock-verifier or performance evidence.

An AST check is cheap and distinguishes code from comments; a targeted test of the actual error path costs more setup and can establish the refusal's behavior for its selected inputs. A full control-flow proof would cost substantially more and was not provided by these fixtures. This comparison is inferred from [894b237e](https://github.com/eunomia-bpf/ebpfos/commit/894b237ee8f2a9f7b33c5fcaaa11f89b4591b6a0). Under [today's compilation and measurement design](../design.md), orchestration tests help catch reporting defects; they do not substitute for C++ compiler checks, stock admission or actual Linux/BusyBox execution, and no runtime speed comparison follows.

## Decision and rule location

[AGENTS.md execution and check hygiene](../../AGENTS.md) requires honest executed claims and checks tied to real bugs. The collection and comment-matching defects were repaired historically.

## Notice it early

Check the collected count/names and demonstrate that deleting the live refusal fails the test. Use the normal command as well as imported test discovery.

The [source flags-read run](../../experiments/archive/formal/formal-f8-source-flag-reads/analysis.md)
corrects another entry mistake: directly running the IRQ-region helper returned
success without invoking its defined main function. The earlier source-IRQ
report's IR row supplied no test evidence. Invoke the compiler runner's actual
entry; the corrected run calls main and records its pass marker and negative
controls. The original empty log remains, and the affected report/CSV/config
state the correction. Unit and KVM checks were separate and remain valid.

The [reference CFG run](../../experiments/archive/formal/formal-f8-reference-cfg/analysis.md)
finds a later runner integration defect: explicit production-tool inputs pass,
but the registered lit bundle lacks `native-context-contracts`, already called
by the fixture's recorded-reference checks. The configured entry fails with
FileNotFoundError. Add that existing tool to the bundle and execute the
configured entry as well as the explicit retained-input path. The earlier
explicit unit and real KVM inference/application checks remain valid within
their stated scope; they did not establish that the default bundle was complete.
