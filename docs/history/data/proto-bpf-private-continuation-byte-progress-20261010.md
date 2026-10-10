# Byte-sized progress fields do not restore private-step admission

Recorded from `results/proto-bpf-private-continuation-byte-progress-20261010/`. Clang/LLVM 18.1.3 compiles C at BPF v3 with `-O2 -g -fno-jump-tables -fno-strict-overflow`; a C++ libbpf harness runs one-vCPU/4-GiB KVM on canonical Linux 7.1.8 #10 SMP PREEMPT. Stock verifier, JIT and budgets are unchanged. Private scalar continuation steps perform one/four/sixteen/forty visits, receiving captured end, cursor and index. Record dispatch and global recurrences remain the same.

The wide control returns cursor and index in separate halves of a 64-bit word. The byte form packs them into the low two bytes of an unsigned return, then masks both decoded fields. The fixture masks end and index to their byte ranges, so this representation does not silently truncate larger source progress. State/result stores and final publication remain; direct outer calls stop at the captured end and retain one call for count zero.

The [stock verdicts and work](proto-bpf-private-continuation-byte-progress-20261010.admission.csv) show every byte and wide form reaching the unchanged work limit. Explicit caller masks and narrower return storage supply no admission improvement. Counters describe failed prefixes, not eventual completed work. The [final native checks](proto-bpf-private-continuation-byte-progress-20261010.checks.csv) match the single-visit oracle across retained count, recurrence and command-pattern samples. No BPF form executes; harness exit zero is completion of the designed rejection controls. The [run scope](proto-bpf-private-continuation-byte-progress-20261010.run-scope.csv) preserves that distinction.

Current assessment: compact progress alone does not make this private fixture tractable to the stock checker. The extended [progress lesson](../../lessons/px2-carried-cursor-reduces-work-with-larger-code.md) retains the contrary result. There are no timings or intermediate observations; final snapshots establish no Linux volatile-effect equivalence, fault/concurrency/lock/IRQ/RCU safety, public pointer authority, product rule or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
