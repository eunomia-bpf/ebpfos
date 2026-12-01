# Placed code and fault lookup records outlived their retirement check

Replacing or freeing JIT text is unsafe while a concurrent caller can still execute it or consult its fault metadata. A probe's own success token can coexist with a kernel crash.

## What happened

On 2026-09-20 [564dda32](https://github.com/eunomia-bpf/ebpfos/commit/564dda32) forked three concurrent test-run workers in a four-vCPU guest while placing a program repeatedly. `results/jit-place-concurrent-unfixed-kvm-20260920/` contained three oopses although the probe reported success. The kernel repair at `20f282c95` delayed retirement of both the copied text and its kallsyms entry used for exception lookup. The corrected raw run, `results/jit-place-concurrent-kvm-20260920/`, reported 200 placements, three runners and zero failures, with no Oops.

[f18e73b8](https://github.com/eunomia-bpf/ebpfos/commit/f18e73b8) repeated twenty placements of a 1,345-function forest while three callers faulted through its 1,344 exception entries (`results/jit-place-forest-concurrent-kvm-20260920/`). These historical modified-kernel tests establish bounded concurrent behavior of that retired placement mechanism, not whole-kernel replacement or today's stock execution.

The complete [kernel repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/20f282c95f631d4363dc871bae977b4a4cb3fe49) gives each copy a separate program shell carrying its own text range and exception table. It registers that shell before redirecting any function entry; the original symbol remains registered. After restoring every entry, it waits for both Tasks Trace RCU and classic RCU, then removes the copy's symbols and releases its storage. The shell's JIT/text/table fields are cleared before shell destruction because that shell does not own the copied allocation. This repairs both the gap in fault lookup during a symbol swap and the gap between restoring an entry and finishing a previously entered call.

The [whole ten-instruction fixture](https://github.com/eunomia-bpf/ebpfos/blob/564dda327fc48bbc0f87c4e99d29538baaa690b1/tests/jit-placement-execution/probe_place_concurrent.c) loads a sleepable SYSCALL program with an unpopulated arena read, a time helper and a return of the loaded word plus one. Its three workers repeatedly issue test-run calls, but discard their results and are not pinned to CPUs; the parent checks its 200 placement returns. Thus the record does not establish a successful-call count for the workers or exercise ordinary non-sleepable entry separately. The [old serial](https://github.com/eunomia-bpf/ebpfos/blob/564dda327fc48bbc0f87c4e99d29538baaa690b1/results/jit-place-concurrent-unfixed-kvm-20260920/stdout.txt) shows three arena faults reaching Oops under `7.1.8-ge90780b4613b-dirty`, followed by `placements=200 runners=3 failures=0`, PASS and exit zero. The [fixed serial](https://github.com/eunomia-bpf/ebpfos/blob/564dda327fc48bbc0f87c4e99d29538baaa690b1/results/jit-place-concurrent-kvm-20260920/stdout.txt) has the same counters without Oops under `7.1.8-gf9d5f0d59072-dirty`. The dirty banners limit exact build identity. The commit diagnoses freed text and missing lookup coverage; the serial alone does not distinguish which defect caused each fault.

## Root cause

The old path freed or unhooked resources before readers finished using them. Text lifetime and metadata lookup lifetime were both required; publication alone drained neither.

## Options and trade-offs

Immediate freeing minimizes retained memory but permits use after retirement. Keeping every version forever avoids that race at unbounded memory cost. Quiescent retirement preserves whole-call versions and retains text plus metadata until the relevant users finish; it costs grace-period latency and temporary storage rather than per-call accounting. This fits today's switching design, while the private placement/cache architecture itself is retired. Scaling a forest tests mechanism cost, not Linux workload speed.

Keeping one symbol owner per copied function costs temporary metadata and allocation work, but preserves fault coverage for both old and new entries. Waiting for the actual reader classes costs two grace periods here; waiting only for classic RCU would omit the sleepable path identified by the repair. The bounded sleepable fixture does not prove that both reader classes were exercised, nor measure complete switching performance. [Repair and publication order](https://github.com/eunomia-bpf/ebpfos-linux/commit/20f282c95f631d4363dc871bae977b4a4cb3fe49), [fixture](https://github.com/eunomia-bpf/ebpfos/blob/564dda327fc48bbc0f87c4e99d29538baaa690b1/tests/jit-placement-execution/probe_place_concurrent.c).

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call epochs and retirement after quiescence; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes a private code cache and requires honest raw failures. [Publication versus retirement](px1-rcu-publication-retirement.md) covers the general protocol distinction.

## Notice it early

Keep callers active during replacement and exercise fault lookup during drain. Record their actual calls and outcomes before claiming worker coverage. The [runner repair](https://github.com/eunomia-bpf/ebpfos/blob/564dda327fc48bbc0f87c4e99d29538baaa690b1/tests/jit-placement-execution/run-kvm.sh) requires exit zero and scans for Oops, BUG and general protection faults; it does not require the probe's PASS token. Inspect the whole guest log alongside the probe result and retain the failing run, as required by [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Related lessons

[JIT fault-fixup placement](jit-fault-fixup-placement.md), [RCU publication and retirement](px1-rcu-publication-retirement.md), [effect retirement](effect-ledger-retirement.md).
