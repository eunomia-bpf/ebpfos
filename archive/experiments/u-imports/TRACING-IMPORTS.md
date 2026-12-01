# Generated non-sleeping tracing imports (2026-10-05)

The C++ splitter now emits a matching-image non-sleeping function table. A
function enters it only when its available LLVM body has no runtime call,
inline assembly, store, atomic operation, volatile load or varargs. The C++
BTF authority generator intersects that proof with its existing typed import
classification. It emits a separate `TRACING` kfunc include without
`KF_SLEEPABLE`; the kernel registers that include as one component-only
tracing set. Imports outside the intersection still follow the ordinary
compiled-source fallback. BTF by itself does not describe sleepability.

On the pinned `de109b8a1` cut manifest, 1,500 distinct imports included 79
BTF-eligible syscall imports; the body proof retained four for tracing, across
nine cut sites. A three-root orchestrated two-cut run generated three of the
four and kept each as a native candidate. The syscall include stayed byte
identical before and after. The test fixture excludes an unknown call, a
volatile read and a global write. Raw C++ tables, fixture log and two-cut
output: `results/u-import-audit-20261005/`.

The reused kernel variant had a different BTF inventory: its own BTF retained
only `__accumulate_pelt_segments` from the four as a typed, non-sleeping
candidate. The variant-specific generated include linked into kernel
`6506dee40`. In a four-vCPU KVM guest, a load-only FENTRY probe calling that
function was denied as an ordinary program (`-13`, kfunc not allowed) and
admitted with `BPF_F_EBPFOS_COMPONENT` (`0`). The guest rebooted with QEMU
exit 0. This verifies registration and the component filter, not execution of
the imported call. Raw link and console: `results/u-import-audit-20261005/`
(`kernel-variant-link.log`, `tracing-guest-final.log`). The variant image was
built from the shared kernel checkout while other workstreams' edits were present;
the result is a focused admission probe, not a canonical BusyBox round.

The current 992-function canonical report still has 756 emitted and seven
admitted among 986 completed roots, using older `de109b8a1` objects on the
`4a73cdb32` image; six roots await a matching-image build. This step did not
rerun that cohort, so its measured compiled/admitted movement is **0/0** and
composed execution remains unmeasured. The new include must be generated
against the exact kernel image used for the next cohort round.
