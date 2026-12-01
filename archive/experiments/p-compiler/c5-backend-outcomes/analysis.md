# Unsupported backend operations

Can an unsupported custom BPF operation reject its whole function without
aborting the caller or losing the original compiler diagnostic?
Can that same driver answer a standard compiler-version query without an input
program?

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

The compiler-identity follow-up starts from SECTION's actual failed
`bpf-codegen --version` query in
`results/section/record-matching-toolchain.log`. The existing driver now accepts
standalone `--version` and `-version`, calls LLVM's own version printer and
labels its BPF target as modified. It prints `Ubuntu LLVM version 18.1.3` in
this build. Compilation and invocation-error handling remain on their existing
paths. The CLI checks, focused backend controls and shared-source native/JIT
KVM comparison pass after rebuilding the same producer. This follow-up uses
the existing October 30 guest `#10`, recorded in the C6 setup, and the shared
working-tree headers; it is not a clean source snapshot. It adds no instruction
to generated functions and makes no compiler-admission claim.

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Before: standard compiler identity query | Unsupported invocation | `compiler-version-before.log`; SECTION toolchain log above |
| After: both standalone version spellings and existing invalid invocations | Pass; LLVM identity and modified BPF target reported | `compiler-version-cli.json` |
| Rebuilt producer's focused backend controls | Pass | `compiler-version-unit.log` |
| Rebuilt producer's native/JIT comparison and missing-frame rejection | Pass | `compiler-version-kvm/run/` |
| Before: unsupported frame operation | Producer aborts; raw LLVM diagnostic retained | `unsupported-frame-before.json` |
| After: same operation | Body-emission status with the same diagnostic | `unsupported-frame-after.json` |
| Real rejection, cleanup and following-function controls | Pass | `backend-outcomes-unit.log` |
| Existing pipeline-failure controls | Pass after correcting standalone import path | `backend-outcomes-boundary-unit-retry.log` |
| Native versus trusted JIT inline assembly | Pass; native effects match | `backend-outcomes-kvm/run/check.stdout.gz` |
| Guest module load, execution and retirement | Pass; final return statuses are successful | `backend-outcomes-kvm/run/*.rc.gz` |
| Shared integration fixture repairs | Pass; current export tables, source recipe and pipeline dependency supplied | `backend-outcomes-integration-retry.log` |
| First full shared run after restart | Fails on stale fixtures and the independent storage-symbol expectation | `../storage-symbols/make-test-post-crash-venv.log` |
| Own full-suite retry before policy change | Interrupted without a final receipt; no completion credit | `make-test-backend-outcomes-recovery2.log` |
| Full-suite ownership after policy change | Maintainer runs centrally; workstream starts no further full suite | `full-test-policy-stop.json` |

[results.csv](results.csv) records the focused verdicts. The existing C6 CSV
also receives the shared native/JIT comparison output. One initial module
unload attempt found a live reference; the existing retirement retry completed
successfully. The raw output preserves that attempt.

The earlier own queued run lost its process without an exit receipt; its empty
log supplies no completion evidence. A fresh locked run was started, then the
turn was interrupted before its final receipt. Under the maintainer's updated
October 30 policy, workstreams run focused unit and KVM controls before committing
and pushing; the maintainer runs the full suite centrally each hour and sends
caused regressions to their originating workstream. No workstream full-suite retry follows.

The first completed full shared run exposed fixture omissions after existing
producer changes. The AOT collection controls now supply their load-result
tables, the cache control includes the relocated shared pipeline dependency,
and image-resume controls record the source-body recipe before exercising their
original ISA, image and inline-body checks. These repairs change test inputs
only. Production admission, compiler recipes, measurement semantics and coverage
remain unchanged. The independent storage-symbol expectation belongs to STORAGE.

## Limits

The version response identifies LLVM and the modified target; it does not
identify an exact repository revision or establish that a build is clean.
Existing ELF build IDs remain separate evidence for the binary used. This CLI
repair adds no backend operation, verifier permission, runtime check or image
coverage. Its detailed KVM extract is
[the existing C6 runner's driver CSV](../../../../experiments/p-compiler/c6/driver-results.csv).

This change adds no frame-address or return-address lowering. The existing
production depth-zero lowering remains in place. The negative controls submit
unsupported intrinsics directly to the backend; a whole function stays native
if an unsupported form reaches that backend decision. Internal compiler crashes,
invalid input and failed output remain pipeline failures. Other backend
diagnostic paths retain their existing behavior.

The execution evidence is a finite trusted-tier comparison of supported
inline assembly. It is not a proof of arbitrary assembly, verifier acceptance
or configured-image gain. MEASURE alone owns whole-image acceptance. The
maintainer owns full repository validation under the updated test policy.

The host controls used the shared working tree during command-boundary
consolidation. That common module move to `runtime/link/pipeline.py` has since
landed as `08f70a567c`. The controls remain finite working-tree evidence,
rather than a clean snapshot validation of the whole image. The kernel
execution setup above records its actual prepared image.

## Conclusion

Unsupported custom operations now use the ordinary backend outcome and retain
their original diagnostic, so they do not abort compilation of unrelated
functions. Focused host controls and the rebuilt-producer KVM comparison pass.
Compiler fix `2270e4c36f` and the existing-fixture repairs `eb8b828a06` are
published on main. This fixes the ordinary backend outcome; it does not mark
the complete C5 or C6 image integration done.
