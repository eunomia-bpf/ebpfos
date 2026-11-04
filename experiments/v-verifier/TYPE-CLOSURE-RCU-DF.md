# Source direction-flag analysis, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The compiler can now bind the original `preempt_schedule_thunk` from the
two selected source callers, `get_task_cred` and `bpf_rcu_read_unlock`.
Its balanced register saves and restores lower to an ordinary call to
the actual `preempt_schedule` C body and a return of the incoming stack
register. The previous direction-flag failure is removed for these callers.
**This is a compiler prerequisite; the RCU read-side pilot is incomplete.**

The compiler fixture passes stock admission and **2,048 paired four-vCPU
KVM comparisons**, with zero return or forty-word state differences.
It adds no Linux function coverage. Confirmed lane totals remain **25
accepted/running functions, eight traced, 44,096 paired cases**. The
adjusted-view offset fix is complete. Neither the requested read-side nor
user-memory transfer pilot has whole-closure admission or execution.

The [x86-64 C ABI](https://gitlab.com/x86-psABIs/x86-64-ABI/-/raw/master/x86-64-ABI/low-level-sys-info.tex)
requires a clear direction flag at C entry and return. The compiler starts
with that fact for ordinary source C functions, then follows actual inline
instructions through their control-flow graph. `std` sets the flag, `cld`
clears it, and decoded arithmetic instructions preserve it. Conflicting
paths, unsupported flag writes, partially decoded assembly, asm-local
branches and custom or naked entry conventions leave the flag unknown.
Loops reach a fixed point. Unreachable blocks do not supply facts.

LLVM's implicit `dirflag` clobber alone is not a decoded flag write;
[Clang adds it to inline assembly generally](https://reviews.llvm.org/D57641).
Operand constraints provide register or address syntax only for instruction
decoding. They supply no pointer, CPU, memory-region or lifetime contract.
A C call preserves an already-clear fact; it does not repair an incoming
set or unknown flag. Generated register-ABI assembly functions remain
distinct from source C prototypes and cannot supply that C-call contract.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-rcu-df-20261007/verified-cfg-controls`, `results/v-df-calls-kvm-verified-20261007`, `results/v-rcu-df-source-verified-20261007`, [results/v-rcu-df-archive-readback-20261007.json (record)](../../archive/history/data/v-rcu-df-archive-readback-20261007.json.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-df).
