# Guarded access, refused replacements and continued updates

All 12 KVM guests pass 384 fixed jobs, 14,352,492 guarded
updates, 1,836 fork/COW snapshots and 78
entry-byte observations. Parent checksums match native controls across every
protocol phase and both configurations. The access probes deliberately try
NOACCESS reads, READONLY writes and the trailing guard in child processes;
all 396 terminate with SIGSEGV. Parent data remains intact.
[Each fault outcome](sodium-access.csv), [guest outcomes](sodium-completions.csv),
[all runtime checks](sodium-checks.csv), [actual lock/free state](../usefulness/sodium-method.csv).
COW snapshots separately verify child modifications do not change parent data.
The unlocked control has no locked-memory claim; default retains 4 KiB until
free. Only the selected user page's absence and VmLck0 are checked after free,
not all possible allocation resources or security properties.

Six cold faulty-body admissions and 12 active admissions reject the retained
real scalar-fault memory body with EACCES and `invalid mem access 'scalar'`.
[Healthy admissions](sodium-admissions.csv), [active refusals](sodium-refusals.csv).
After the 12 active refusals, 196,620 updates and
204 COW snapshots finish before any healthy
publication. Active entry bytes/state match; inactive compiled copies receive
0 counted calls in those windows. Default zero-hit batches prove continued
library work, not execution of the selected memory predicate.
[Survivor windows](sodium-survivors.csv),
[call counts](../coverage/sodium-survivor-calls.csv).

Stale publication requests refuse, forced workload failure restores native
code, and the surviving guarded allocation continues before cleanup.
[Recovery observations](sodium-recovery.csv). These are finite application,
permission and code-binding checks, not proofs for all kernel inputs or an
inverse for state. Source writes, verifier semantics and budgets are unchanged.
Prior fragmentation/ENOMEM after code rollback remains a known limitation;
old-frame drain and physical graph reclamation are not demonstrated.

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
