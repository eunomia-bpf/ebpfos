# Generic native cohort owner

`route_registry.cpp` emits one 48-byte binding record from each native bridge's
compiler metadata: source name, slot storage, compiled/fallback counters,
resolved native BTF ID, and source role. Records share a COMDAT for weak/strong
implementations; their relocations select the winning native storage. The
entry and binding passes preserve weak linkage. The host check exercises
record retention, strong overrides, and unchanged pointer/64-bit call ABI.

`cohort_bindings.c` is a built-in KVM test owner for these records. Its ioctl
interface accepts a function name and published object handle, never a code
address or a manually described prototype. It installs the stable slot with
release ordering. Clear its storage, then quiesce the root before retiring an
admission. Roots stay alive for the lifetime of this test guest.

`build_native_cohort.py` archives the pinned kernel revision without modifying
the submodule, reuses one output directory, and runs normal Clang/Kbuild with
the entry, binding and registry passes. The round's frozen manifest prevents
a concurrent M2 repin from silently changing this build's kernel variant.
`compose_admitted.c` reloads exact accepted ELF objects, leases precisely their
referenced maps, publishes them together, binds their compiler-generated
storage, compares BusyBox output, reads counters, clears and drains. Counter
windows include their control boundaries; output comparison follows drain.
This path generates no C prototypes or BPF program in Python.

## Measured round: de109b8a1, 2026-10-05

The frozen table matches `c3cbc63f` byte for byte: **1,015 functions**. LLVM
18.1.3 / C++ snapshot `2461a94b` builds **779**, with 195 codegen, 39 entry and
two lowering failures. The canonical four-vCPU KVM guest attempts all 779:
**seven stock admissions**, 350 resolution failures, 421 verifier failures
and one libbpf call-link failure. Leading groups: 322 missing variable BTF,
219 denied native kfuncs, 64 typed-container offsets. All original per-function
diagnostics remain in `results/r-unified-de109-20261005/guest.log` and
`stock-loads.tsv`; detailed first-stage clusters are `admission-clusters.json`.

Admitted: `__accumulate_pelt_segments`, `arch_cpu_idle_exit`,
`fault_in_kernel_space`, `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle`,
`special_mapping_close`, `vruntime_eligible`. This admission guest installs no
bindings; its equal native controls establish no compiled execution.

The generic native image builds and links. Its attempted four-vCPU KVM run
exits QEMU zero before `/init`/`F_GUEST_BEGIN`; no composition/call-counter
verdict is available. Raw: `.../composed/guest-wire.log`, `guest-command.json`,
`failure-summary.json`. Do not use its native image as execution evidence.

Three distinct blockers stopped this native oracle, without another retry:

1. Missing generated kernel headers during external owner compilation;
   fixed by normal Kbuild `prepare`. Raw `.../native-before-prepare/`.
2. Duplicate generated symbols for native weak defaults; fixed by preserving
   weak linkage and deduplicating binding records. Raw
   `.../native-before-weak-linkage/native-build-3.log`.
3. The linked image fails before the init marker; cause unestablished.
   Raw `.../composed/`. No workaround or function exclusion was added.

**Last completed unified composed count: zero.** Failed native execution has
unmeasured compiled calls and fallbacks. The earlier 784/1,031 -> 779/1,015
compiled and six -> seven admissions compare different cohorts/images and
compiler revisions, not an isolated lowering improvement. M2 published newer
pins during this round; their cohorts require a separate matching run.

Exact ELF outputs are archived under `.build/r-de109-route/unified/objects.tar.gz`.
Shared loose cut/ELF inputs remain because P/M2 are using them. Large finished
compiler logs are compressed individually. The redundant source snapshot and
duplicate cut archive were removed; the native image/BTF remain in the reused
build directory for diagnosis.

## Early-boot diagnosis and native target fix, 2026-10-05

On explicit resume, early serial logging of the same failed native image
identified an invalid opcode in `insert_vmap_area_augment`'s generated
bridge: LLVM vectorized its four pointer NULL checks with SSE, before
kernel FPU setup. The binding pass had lost the frontend target features.
It now propagates source target CPU/features/tuning, no-implicit-float and
no-red-zone to both generated native functions. Source semantic attributes
are still not copied to the effectful bridge.

Six host binding tests pass, including optimized four-pointer machine code
with no SIMD registers. Raw `results/r-native-boot-20261005/` contains the
actual boot fault and host test log. This diagnoses the failed guest and
checks code production; the fixed native image has not yet run. Latest
completed counts remain 779 built / seven admitted / zero composed on the
de109 cohort. The current c58 cohort has 1,016 functions and needs a fresh
matching round.
