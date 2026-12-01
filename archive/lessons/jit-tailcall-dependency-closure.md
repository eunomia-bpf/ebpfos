# Moving JIT bytes missed the tail-call dependencies

A JIT body is not an independently movable code object when its emitted addresses depend on kernel program arrays, counters or entrypoints that the relocation list omits.

## What happened

On 2026-09-20 [commit 30eeb621](https://github.com/eunomia-bpf/ebpfos/commit/30eeb621) reports an int3 kernel panic from ebpfos_jit_place_ioctl while placing a real tail call. The emission carried original-kernel addresses with no relocation records. Historical kernel commit `090ec7f36` marked it undescribed and placement returned EOPNOTSUPP; probe_place_tailcall.c required that refusal. The same commit reports 200 concurrent placements and a separate 1,345-function forest, which establish only the tested placement cases.

The complete [emitter repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/090ec7f361f9aa7ff320b414fd2521c7af5c3355) marks both JIT-lowered direct and dynamic `BPF_TAIL_CALL` sequences as undescribed, recording the emitted span. It makes the historical mover refuse that class; it does not make the ordinary program's original JIT execution invalid. The [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/30eeb62167573d8e457dd243cd466e992035f431/tests/jit-placement-execution/probe_place_tailcall.c) installs a target returning seven in a one-entry program array and loads a caller with a tail call and fallback return one. It requests placement without first executing the original caller, so this is evidence of refusal for admitted tail-call structure, not a measured return of seven.

The [retained serial](https://github.com/eunomia-bpf/ebpfos/blob/30eeb62167573d8e457dd243cd466e992035f431/results/jit-place-tailcall-kvm-20260920/stdout.txt) under `7.1.8-g20f282c95f63-dirty` records `refused errno=95`, `JIT_PLACE_TAILCALL_PASS` and `probe_exit=0`; it also contains two `vfree` warnings with `ebpfos_jit_place_release` in the stack. Refusal succeeded, but the run was not warning-free. The fixture has a separate zero-exit SKIP branch when the program type cannot load a tail call, and the [runner](https://github.com/eunomia-bpf/ebpfos/blob/30eeb62167573d8e457dd243cd466e992035f431/tests/jit-placement-execution/run-kvm.sh) checks exit zero and absence of Oops/BUG/general-protection faults without requiring the PASS token or rejecting warnings. Inference: its general success check could accept that SKIP branch; this retained run actually reaches refusal and PASS. No pre-fix panic serial was recovered in this source cross-check. Raw: `results/jit-place-tailcall-kvm-20260920/`.

## Root cause

The placement interface treated a partial relocation inventory as a complete dependency inventory, as the panic analysis records.

## Options and trade-offs

Copying bytes is fast but unsafe with missing dependencies. Refusing an undescribed program preserves safety and reduces supported coverage. Teaching a private mover every JIT dependency adds substantial kernel maintenance and conflicts with today’s ban on project code caches. Letting the stock JIT own final code and lifetime fits the current substrate; the old forest throughput does not establish Linux performance.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits project JITs and code caches; [design L1 substrate](../../docs/design.md) uses normal BPF loading. The historical refusal fixed the observed placement panic without completing the successor kernel.

## Notice it early

Exercise real tail calls and inspect emitted absolute dependencies, including ones absent from relocation tables. Require the refusal witness, distinguish SKIP from PASS, and inspect cleanup warnings even when the expected errno is returned. These checks address the actual [fixture branches and runner](https://github.com/eunomia-bpf/ebpfos/blob/30eeb62167573d8e457dd243cd466e992035f431/tests/jit-placement-execution/run-kvm.sh). A plain-call forest is not a tail-call control.
