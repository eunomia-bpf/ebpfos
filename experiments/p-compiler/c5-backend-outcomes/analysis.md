# Unsupported backend operations

Can an unsupported custom BPF operation reject its whole function without
aborting the caller or losing the original compiler diagnostic?

The retained C5 ranking includes `codegen: unimplemented opcode`. A valid
depth-one `llvm.frameaddress` input still aborted the current modified LLVM
18.1.3 producer before this change. Its raw diagnostic was
`LLVM ERROR: unimplemented opcode: 21`. The shared command boundary correctly
treated that signal as a pipeline failure, so the caller could not retain the
function as a normal backend rejection and continue.

The existing upstream BPF patch path now marks the default unsupported custom
operation diagnostic as an emission error. The existing producer fatal handler
returns its body-emission status. The shared emitter removes the partial
object, retains the raw diagnostic, and can compile the next complete function.
This is one rule for the backend operation class; it adds no function list,
preflight refusal, operation emulation or runtime instruction.

## Setup

The producer was rebuilt in `/workspaces/asm-inputs/build` from the pinned
LLVM 18.1.3 BPF source and this repository's patches. The workspace fault had
emptied the new patch and generated target sources; the patch was recreated
and the generated files restored from the intact upstream cache. Interrupted
jobs receive no credit. [config.json](config.json) records the rerun commands.

Focused host controls submit valid frame-address and return-address IR plus
an intentional x86 assembler rejection through `runtime/link/pipeline.py`.
Each checks the real producer status, original diagnostic, partial-output
cleanup and successful following-function emission. Separate existing boundary
controls retain pipeline failures for missing inputs, interrupted commands and
unexpected statuses. Their first standalone invocation lacked the test import
path; the corrected invocation passes, with both logs retained.

The real KVM rerun compiles the existing shared C inline-assembly fixture
natively and through the rebuilt producer. It uses the prepared Linux
`7.1.8+ #3 SMP PREEMPT Fri Oct 30 01:25:40 UTC 2026` image, host CPU,
BusyBox initramfs, 2048 MiB and `noapic`. This is a modified predecessor image,
not a clean build of current kernel HEAD. The existing control checks normal
tier rejection, actual trusted JIT execution, native return values, memory,
register preservation, interrupt state, patched alternatives and static keys.

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Before: unsupported frame operation | Producer aborts; raw LLVM diagnostic retained | `unsupported-frame-before.json` |
| After: same operation | Body-emission status with the same diagnostic | `unsupported-frame-after.json` |
| Real rejection, cleanup and following-function controls | Pass | `backend-outcomes-unit.log` |
| Existing pipeline-failure controls | Pass after correcting standalone import path | `backend-outcomes-boundary-unit-retry.log` |
| Native versus trusted JIT inline assembly | Pass; native effects match | `backend-outcomes-kvm/run/check.stdout.gz` |
| Guest module load, execution and retirement | Pass; final return statuses are successful | `backend-outcomes-kvm/run/*.rc.gz` |
| Shared integration fixture repairs | Pass; current export tables, source recipe and pipeline dependency supplied | `backend-outcomes-integration-retry.log` |
| First full shared run after restart | Fails on stale fixtures and the independent storage-symbol expectation | `../storage-symbols/make-test-post-crash-venv.log` |
| Own full `make test` after restart | Invoked through the shared test lock; result pending | `make-test-backend-outcomes-recovery2.log` |

[results.csv](results.csv) records the focused verdicts. The existing C6 CSV
also receives the shared native/JIT comparison output. One initial module
unload attempt found a live reference; the existing retirement retry completed
successfully. The raw output preserves that attempt.

The earlier own queued run lost its process without an exit receipt; its empty
log supplies no completion evidence. A fresh locked run was started.

The first completed full shared run exposed fixture omissions after existing
producer changes. The AOT collection controls now supply their load-result
tables, the cache control includes the relocated shared pipeline dependency,
and image-resume controls record the source-body recipe before exercising their
original ISA, image and inline-body checks. These repairs change test inputs
only. Production admission, compiler recipes, measurement semantics and coverage
remain unchanged. The independent storage-symbol expectation belongs to STORAGE.

## Limits

This change adds no frame-address or return-address lowering. The existing
production depth-zero lowering remains in place. The negative controls submit
unsupported intrinsics directly to the backend; a whole function stays native
if an unsupported form reaches that backend decision. Internal compiler crashes,
invalid input and failed output remain pipeline failures. Other backend
diagnostic paths retain their existing behavior.

The execution evidence is a finite trusted-tier comparison of supported
inline assembly. It is not a proof of arbitrary assembly, verifier acceptance
or configured-image gain. MEASURE alone owns whole-image acceptance. Full
repository validation remains pending.

## Conclusion

Unsupported custom operations now use the ordinary backend outcome and retain
their original diagnostic, so they do not abort compilation of unrelated
functions. Focused host controls and the rebuilt-producer KVM comparison pass.
The full shared test result remains an integration requirement; this report
does not mark the complete C5 or C6 schedule item done.
