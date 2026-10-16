# Guarded API coverage depends on actual allocation flags

One ordinary `mm` entry, is_mergeable_anon_vma, is selected and installed in
each compiled guest, using two bodies of the existing original/revised policy.
Both are freshly verified. This adds no new admission and does not expand the
previous 272-entry cohort. The function belongs to the fixed 1,012-function
canonical BusyBox trace; native and all other kernel code remain separate
from selected-entry coverage.

| Configuration | Native batch calls | Original compiled batch calls | Revised compiled batch calls |
|---|---:|---:|---:|
| Default locked | 0 | 0 | 0 |
| Explicit unlock | 262,416 | 131,208 | 131,208 |

[Entry counts](sodium-entries.csv), [every batch](sodium-calls.csv),
[all observed phases including restoration](sodium-phase-calls.csv).
Counts include ordinary and post-refusal batches, report-time library calls,
snapshots and IPC under phase 3. They are not exactly one call per update.
The removable observer selects only the named parent, ev-sodium; child fault
probes/COW writers, controller and BusyBox are excluded. All observer recursion
misses are 0. [Observer outcomes](sodium-misses.csv).

Default locking gives 0 selected-entry batch calls despite many mprotect API
operations. The source flags check in is_mergeable_vma can reject a prospective
merge before the selected anon_vma predicate; VM_LOCKED is not one of its
ignored sticky flags. This source inspection explains why API names alone
cannot establish predicate coverage, without claiming a per-call stack trace.
Observed lock state is 4 KiB in default and 0 after explicit unlock. The latter
exercises the selected body and demonstrates the conditional benefit.

In post-refusal counted batches the inactive compiled copy receives 0 calls;
actual active counts stay in [survivor calls](sodium-survivor-calls.csv).
Default zero-hit batches establish application continuation, not compiled
entry execution in those windows. Broader subsystem source/closure coverage
and other-entry costs remain open.

Raw: `results/ev-eval-20261016-22/`. Twelve real serial KVM guests (six per
configuration) use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB
and actual TSC readbacks. Image SHA256:
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
Kernel/source tools are Clang/LLD 18.1.3; the C client uses GCC 13.3.0.
The selected original/revised memory objects are EV16's complete-source
BPFv3 emissions (220/279 processed instructions, 508/720 JIT bytes). The
controller, manager and those bodies are retained EV19 inputs, with only the
manifest narrowed to one entry. New C client/removable counter use the public
API of unmodified Ubuntu libsodium 1.0.18-1ubuntu0.24.04.1 binary/header packages;
no packages are installed on the host. The prebuilt library's compiler is not
established by its stripped ELF. Actual packages, loaded library, dependencies,
build commands, frozen binaries and guest inputs are retained.

The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
are unchanged. No whole-image batch, new native registration, kernel,
verifier/JIT/budget/authority or runtime-product change. This remains partial
native Linux with the open native boundary, not a complete eBPF subsystem.
[Runner](../sodium_run.py), [reader](../sodium_report.py),
[C client](../usefulness/sodium_live.c). The guarded API's
[primary documentation](https://doc.libsodium.org/memory_management) describes
its page protections, locking and public unlock operation.
