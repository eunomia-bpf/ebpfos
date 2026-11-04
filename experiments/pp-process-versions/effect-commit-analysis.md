# Effect publication and result handoff

The cold runtime can now protect one effect and its persistent result as one
non-interruptible interval. Separate native and compiled KVM boots pass **32
protected cases** on real aliased file graphs: each preserves exactly `AuvBC`
through cancellation, failed cleanup, inverse migration and selector rollback.
The **32 deliberately unsafe replay controls** produce `AuvBCBC`. A result still
reporting EINPROGRESS does not establish that an external effect never happened.
[Cases](../../archive/experiments/pp-process-versions/effect-commit-data/cases.csv), [outcomes](../../archive/experiments/pp-process-versions/effect-commit-data/outcomes.csv).

[The generic helper](../rt-live/function_view_effect.h) disables cancellation,
calls one operation, stores its native signed-word result and errno in surviving
caller storage, then restores the incoming cancellation state/type using the
existing cold helper. It takes no owner mutex and can run inside an interruptible
apply. Negative results retain errno; successful results record error zero.
NULL storage refuses before invoking the operation. Actual KVM controls retain
−1/EIO and a positive **2^40** result without narrowing it to the existing int
update-result type. Owner88/selected40/update-result8 stay unchanged; the new
separate effect result is16 bytes on the executed LP64 ABI.
[Controls](../../archive/experiments/pp-process-versions/effect-commit-data/controls.csv), [layout](../../archive/experiments/pp-process-versions/effect-commit-data/owner-layout.csv).

The callback must return normally without changing cancellation mode, throwing
or longjmp. It owns partial-failure cleanup and may block; pending cancellation
then waits for its return. The caller supplies serialization and surviving
storage, argument, object and code leases. A receipt records a return value,
not inferred effects, a durable transaction, process-death recovery or automatic
retry permission. Its interpretation remains source-specific.

Each guest runs two process groups with opposite file-owned split/remap policy
versions, both selection phases, both FD_CLOEXEC states and incoming deferred
or asynchronous cancellation. Apply constructs a provisional file and two aliases,
performs the existing generated16→24-byte owned progress-record migration, writes
`A`, then waits for a fork descendant to consume it, append `uv` and acknowledge.
The next operation writes `BC` and blocks in a read before returning. The controller
confirms the actual read syscall/fd and requests cancellation in that window.
Protected operations need gate release before cancellation completes; unsafe
controls complete without it. Cleanup checks the published owner journal and
reacquires its lock. The diagnostic write count is never used by inverse/replay.

Protected receipts contain2/0, letting the source inverse project accepted3,
delivered1 before rollback. Unprotected receipts remain−1/EINPROGRESS, retaining
accepted1/delivered1. Both paths encounter an unaligned alias-unmap EINVAL,
reverse-migration ERANGE and actual RLIMIT_NOFILE-induced selector dup3 EBADF.
After repair, three inverse calls suffice; an idle retry invokes none. Old
descriptors, flags and method bindings restore; a fresh constructor captures both
restored methods. The unsafe control explicitly retries `BC` on an absent receipt,
demonstrating two duplicate bytes per case. This is a constructed counterexample,
not required behavior of the legacy API. Both histories are read through EOF.
Final logical progress3/3 in the control does not erase its duplicated output.
Protected output totals160 bytes; controls224 bytes, including64 duplicate bytes.
[Objects](../../archive/experiments/pp-process-versions/effect-commit-data/objects.csv), [methods](../../archive/experiments/pp-process-versions/effect-commit-data/methods.csv),
[checked obligations and limits](../../archive/experiments/pp-process-versions/effect-commit-data/compatibility.csv).

The [reader](effect_commit_report.py) compares all new native/compiled case and
method receipts. The preceding strict readers receive a temporary view excluding
only `factory-commit-*`, independently checked against untouched raw observations.
All33 retained regression tables pass with their original subset scopes. Actual
full logs contain **1,312 split/1,280 remap checks per guest**, with no unexpected
failures. Six host C/C++ syntax checks pass. Four policy executable sections
remain byte-identical to the preceding interruption run. **Zero timing samples**;
ordinary bindings and methods are unchanged, total per-call cost unisolated.
[Retained scope](../../archive/experiments/pp-process-versions/effect-commit-data/retained-scope.csv),
[clients](../../archive/experiments/pp-process-versions/effect-commit-data/client-compatibility.csv),
[policy bytes](../../archive/experiments/pp-process-versions/effect-commit-data/policy-code.csv).

The compiled guest loads, links and restores the historical272-original/
230-scheduler PP cohort with2,062 matching entry-byte checks, zero controller
errors and complete BusyBox workload equality to separately booted native Linux.
All816 original object/authority/final-IR inputs equal the retained PP bundle.
Both boots use its actual Linux7.1.8 #6 image,4 vCPUs/2GiB and TSC readback;
LLVM18.1.3 BPF and GCC13.3.0 native bootstrap stimulus. Existing L1 extensions,
inherited2,048-subprogram ceiling and1,000,000 processed-instruction budget remain.
No kernel, verifier, JIT, budget or KOperation change.
[Images](../../archive/experiments/pp-process-versions/effect-commit-data/images.csv), [runtime](../../archive/experiments/pp-process-versions/effect-commit-data/shared-runtime.csv),
[all boots](../../archive/experiments/pp-process-versions/effect-commit-data/guest-attempts.csv),
[input identity](../../archive/experiments/pp-process-versions/effect-commit-data/retained-artifacts.csv).

**Whole image linked in place remains2,334 together** at this publication;
the independent bounded arrival cut emitted two functions and their live switch
is in progress. This historical PP replay adds no unique-function coverage.
No whole-image compiler/admission batch runs. PoC5 advances through the actual
effect/result cancellation window. The helper and callbacks are native bootstrap;
source alias membership, inverse semantics and leases remain supplied. Automatic
compatibility inference, two stateful scheduler algorithms, worker/IRQ propagation,
general sleeping compiled-frame repair and agent-evolution acceptance remain open.

Raw:`results/rt-pp-effect-commit-20261017-01/validated/{native,compiled}/`.
[Archives](../../archive/experiments/pp-process-versions/effect-commit-data/archives.csv) retain exact frozen sources, native and
BPF executables, generated migration, commands and compact observations; both ZIPs
pass full CRC. The835-member historical PP replay bundle remains a dependency.
Owned completed scratch/raw retire after this analysis and extracts push; two RT
build roots remain below3GiB each.

After `0440b5070` was pushed, [retirement](../../archive/experiments/pp-process-versions/effect-commit-data/retirement.csv) removed 3,700 completed files/417,132,544 allocated bytes across two owned build/raw paths. The inventory was persisted before deletion and each completion retained. Raw directory citations above are historical. All 7,005 canonical cohort/repair object-authority-final-IR references, both manifests, runtime quarantine, both image pairs, the shared PP input bundle and preceding PP/shared-memory archives remain hash-identical. Compact observations reproduce 38 effect-result and retained regression CSVs byte-for-byte, preserving earlier subset scopes. Both exact new archives pass CRC and SHA256. [Readback](../../archive/experiments/pp-process-versions/effect-commit-data/retirement-checks.csv). No live reader or foreign path was removed; two reusable RT roots remain below3GiB.
