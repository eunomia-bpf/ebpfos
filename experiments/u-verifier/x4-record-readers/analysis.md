# Read-only record arguments

Question: can an original source record reader retain its typed read interface
instead of being described as writable byte memory at an independent global
call, while preserving typed write authority?

The retained BTF argument failures include erased writable-memory interfaces.
The existing verifier correctly refuses that loss of field write authority.
This compiler rule uses its existing `arg:untrusted` record interface under A.
It checks the complete source record layout against the image BTF and follows
all derived-address uses and defined forwarding callees. Writes, writing
atomics, escapes, aggregate ABI roles and explicit pointer contracts remain
excluded. An unknown callee needs both a read-only and no-capture promise;
no-capture alone permits writes. The rule depends on the object type, so renamed
source helpers do not need a matching native function spelling. It changes no
source instructions, addresses, prototype or LLVM non-null fact.

Setup: [config.json](config.json) records the retained prepared guest and its
source patch chain, rather than the moving kernel HEAD. Both arms use that same
KVM image and LLVM18.1.3 BPF backend, with the kernel's unsigned-char convention.
The candidate adds only inferred BTF contracts. Production supplies the image
through `EBPFOS_TYPE_BTF`; explicit `--btf` takes priority. The unit and KVM
regressions exercise the actual `compile_trusted` API without that CLI option.
For execution, the fixture drops the generated load-only caller and restores
its original program section, keeping original executable bytes identical.
The generated reachability caller never executes. The focused test reads the real
core `generic_ro_fops`, and tests ordinary stack inputs and nullable/faulting
addresses under the existing read rule. Original driver emission, idempotence,
source instruction identity and mismatched layouts are checked by the units.

| Focused check | Result |
| --- | --- |
| Untagged record reader | Retained normal rejection |
| Inferred scalar, nullable and pointer-field reads | Verify and execute with expected values |
| Forwarding and original stack arguments | Verify and execute |
| Default production environment and packaging API | Infer contracts; original program verifies and executes; unsafe trust promotion rejects |
| Executable BPF instruction bytes | Identical across compiler arms |
| Unknown no-capture-only callee and incompatible layout | No inferred contract; source still reaches normal compilation |
| Explicit write and trusted-pointer controls | Reject without execution for the intended permission/provenance reason |
| Compiler units and complete `make test` | Pass |

The initial fixture used the wrong char convention and failed layout matching.
The first hook omitted the environment used by actual packaging; the production
API regression caught that gap and the corrected hook consumes the existing
compiler input. Clang also specialized singleton arguments despite an unoptimized caller;
volatile inputs and an empty compiler register barrier retain the actual call
without adding executable instructions. The test checks one loaded pointer,
not a later volatile reload. The first full suite hit a shared libbpf/UAPI mismatch for `BPF_BTF_SOURCE`.
Rebuilding the matching library fixed its focused retries; the clean complete
`make test` subsequently passed. Failed attempts and exact diagnostics remain in
`results/u-x4-record-readers/`; [results.csv](results.csv) lists final evidence.

Limits: this is a focused compiler mechanism using the unchanged upstream
verifier. It grants no trusted pointer, writable span, non-nullness or lifetime.
Pointer fields retain their typed rules. It does not establish admission of an
original Linux body, cover writable record arguments, or supply whole-image
counts. The BTF argument class and X4 stay active; MEASURE owns coverage.

Conclusion: preserve complete read-only source records and use the existing
upstream read rule. Keep the typed write-authority rejection. No separate
verifier or run-time check is needed for this mechanism.
