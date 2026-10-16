# Public guarded-memory APIs expose a conditional benefit

The existing agent proposal in ordinary `mm/vma.c` runs through unmodified
libsodium's guarded-memory API. `is_mergeable_anon_vma` has no extension hook;
the [agent C diff](single-user-merge.patch) defers selected populated merges
for a single-mm-user snapshot, map_count below 128 and more than 16 slots of
headroom. Original and revised complete-source bodies are verified and
switched at the original entry through Linux's own callers. This reuses the
proposal, without introducing a new edit or scheduler policy.

| Guarded allocation configuration | Observed VmLck | Revised/original ordinary batch cost | Interpretation |
|---|---:|---:|---|
| Default sodium_malloc locking | 4 KiB | 1.005–1.022x | No measured policy benefit; 0 selected-entry batch calls |
| Explicit sodium_munlock before initializing the data | 0 KiB | 0.375–0.388x | 61.2–62.5% lower batch cost in this unlocked control |

[Every batch and three-sample medians](sodium-batches.csv),
[all comparisons](sodium-benefit.csv), [actual modes and lock state](sodium-method.csv).
The unlocked control explicitly removes locking with a public library API,
which zeroes the buffer before initialization. Page permissions and guards
stay enabled. Its benefit cannot establish faster default locked allocations
or a security-equivalent replacement for memory locking.

The C driver keeps one 256-byte allocation and process alive for a 1,048,576
update stream, controlled updates, code restoration and cleanup. Each update
makes the buffer writable, updates 32 words, then makes it inaccessible again.
Each stable batch performs 16,384 updates plus 16 fork/COW snapshots. Timing
includes library calls, data/shadow updates and those snapshots, but excludes
initial allocation, final free, protocol waits, report-time scans and the
extra protection/fault probes between batches. Two ordinary native/compiled
pairs reverse guest order; counted controls stay separate. This is a custom
C driver of a real library, not a complete application or crypto-throughput
benchmark. [All protocol events](sodium-events.csv),
[process/lock observations](sodium-states.csv).

All 14,352,492 updates, 1,836 COW snapshots and
396 bounded access-fault probes pass. Forked probes test
reads under NOACCESS, writes under READONLY and the trailing guard; each dies
with SIGSEGV, while the parent data stays intact. The selected user page is
unmapped after free and VmLck returns to 0. This tests specific data and access
cases; it does not prove broad functional/security equivalence. The small
mm_users snapshot is not an ownership/lifetime proof. Earlier extra VMAs and
late-limit ENOMEM after memory-code rollback remain; no general state inverse
is added. Native changed-policy evidence remains the earlier
[separate source oracle](../overhead/native-oracle-analysis.md).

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
