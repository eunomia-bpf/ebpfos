# Generic direct-function route, 2026-10-03

The BTF generator emitted a typed x86 stub for the unchanged
`__accumulate_pelt_segments(u64, u32, u32) -> u32` source function from the
BusyBox-executed set. The IR entry generator retained its lowered source body,
replaced the synthetic zero-argument `syscall` load probe with a real-argument
`raw_tracepoint` entry, and emitted canonical BPF. The original function and
its callers were not rewritten. Both generators reject pointer arguments;
`rw_verify_area` therefore remains outside this first route subset.

The stock verifier admitted the real-argument object on the original matching
image (`results/r-function-route-20261003/admit-only/console.log`). The route
kernel image has SHA-256 `34c44e9de461cf4cb29349d861717c363bce8a1c0b60a949943b501e4c8a9f4a`.
In its real 4-vCPU, 3-GiB KVM guest, the ioctl redirected the existing native
function through ftrace to the typed stub. Before publication, 42 calls fell
back to native. After the source-derived program was sealed and published,
43 calls reached the compiled provider at epoch 1, provider 2; the fallback
counter stayed 42. Disabling the route drained it. BusyBox printed `EBPFOS`
and `hello from the initramfs`. Raw console:
`results/r-function-route-20261003/live/console.log`.

The target is pure scalar code and this run checks route use and workload
continuity. It does not compare every returned scalar with native or measure
a composed BusyBox call share. The latest complete old-image set census remains
163/1,021 BPF compiled and 51/1,021 stock-verifier admissions
(`results/r-scalar-root-20261003/full/coverage.tsv`); this route step changes
those counts by **+0 compiled, +0 verified**. It changes observed compiled
calls in this targeted guest from zero to 43.
The repository `make kvm-test` gate also passed all 10 real-KVM cases with
this change (`results/kvm-test-20261003T073848Z/`).

## M2 handoff

Generate stubs from the target image's `vmlinux` BTF with
`tools/componentizer/function_route/generate.py`, then build the kernel with
`function_stubs_generated.c`. For each admitted lowered ABI module, run
`tools/componentizer/function_route/entry.py` to emit the real-argument
provider. Seal/publish it with the existing 96-byte IRQ ABI, then use
`EBPFOS_IOC_FUNCTION_ROUTE` to bind its symbol to the root handle and role.
The reference admission, publication, BusyBox workload, counters and drain
are in `tests/component-function-route/runner.c` and `run-kvm.sh`. Pointer
and aggregate functions need a typed contract and provider entry before
joining this route; raw pointer bits must not be exposed as a writable BPF
object.
