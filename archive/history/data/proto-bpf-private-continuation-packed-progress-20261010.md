# Packing cursor and index loses private-step admission

Recorded from `results/proto-bpf-private-continuation-packed-progress-20261010/`. Clang/LLVM 18.1.3 compiles C at BPF v3 with `-O2 -g -fno-jump-tables -fno-strict-overflow`; a C++ libbpf harness runs in one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT. Stock verifier, JIT and budgets are unchanged. Private scalar continuation state, captured end, direct static steps and the record-pointer dispatcher feed the same global recurrences. Steps cover one/four/sixteen/forty visits with bounded outer calls, including one call for count zero.

The [load verdicts and work](proto-bpf-private-continuation-packed-progress-20261010.admission.csv) retain loader returns, errno and stock counters. Incidental errno with successful return is not load failure, and work-limit prefixes cannot estimate completed checking. The [final comparisons](proto-bpf-private-continuation-packed-progress-20261010.checks.csv) preserve count, recurrence and command-pattern samples: native and admitted BPF agree with the single-visit oracle. Rejected BPF never executes. The [run scope](proto-bpf-private-continuation-packed-progress-20261010.run-scope.csv) separates harness and guest completion. No timings or intermediate observations are measured.

The cursor-only control carries unsigned cursor but reloads private volatile index. The packed form returns a 64-bit word containing cursor in its low half and index in its high half, passing both into the next step. Both start progress at zero and retain continuation/result stores and final publication. The compressed source explicitly masks the indexed record access and decodes both halves after each call.

Cursor-only controls admit at one/four/sixteen visits and reject at forty, reproducing the carried-cursor run. Every packed form reaches the unchanged work limit, including the formerly admitted smaller steps. Native packed final comparisons pass, but no packed BPF entry executes. Fewer private state reads therefore do not predict stock admission. Passing index and changing return width/value flow also change the checking problem; this does not isolate one instruction or establish why the checker grows.

Current assessment: the packed result is a source-fixture observation, with no product rule or exact threshold. Final agreement cannot justify deleting volatile index reads in Linux or establish intermediate effects, faults, concurrency, lock/IRQ/RCU state, pointer authority or replacement safety. The extended [progress-transport lesson](../../lessons/px2-carried-cursor-reduces-work-with-larger-code.md) retains this contrary result. No runtime speed or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
