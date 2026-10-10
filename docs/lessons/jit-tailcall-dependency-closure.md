# Moving JIT bytes missed the tail-call dependencies

A JIT body is not an independently movable code object when its emitted addresses depend on kernel program arrays, counters or entrypoints that the relocation list omits.

## What happened

On 2026-09-20 [commit 30eeb621](https://github.com/eunomia-bpf/ebpfos/commit/30eeb621) reports an int3 kernel panic from ebpfos_jit_place_ioctl while placing a real tail call. The emission carried original-kernel addresses with no relocation records. Historical kernel commit `090ec7f36` marked it undescribed and placement returned EOPNOTSUPP; probe_place_tailcall.c required that refusal. The same commit reports 200 concurrent placements and a separate 1,345-function forest, which establish only the tested placement cases.

## Root cause

The placement interface treated a partial relocation inventory as a complete dependency inventory, as the panic analysis records.

## Options and trade-offs

Copying bytes is fast but unsafe with missing dependencies. Refusing an undescribed program preserves safety and reduces supported coverage. Teaching a private mover every JIT dependency adds substantial kernel maintenance and conflicts with today’s ban on project code caches. Letting the stock JIT own final code and lifetime fits the current substrate; the old forest throughput does not establish Linux performance.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits project JITs and code caches; [design L1 substrate](../design.md) uses normal BPF loading. The historical refusal fixed the observed placement panic without completing the successor kernel.

## Notice it early

Exercise real tail calls and inspect emitted absolute dependencies, including ones absent from relocation tables. A plain-call forest is not a tail-call control.
