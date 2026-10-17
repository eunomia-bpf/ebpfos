# Word-byte swapping changes a live carry consumer

Recorded from `results/px3-word-byte-swap-carry-20261010-01/`. A native module built with GCC 13.3.0 runs in four-vCPU KVM, QEMU 8.2.2, on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42. The guest reports AMD EPYC 7R12 and MOVBE support. Preemption-disabled tasks and pinned hard timers run on CPU 1; worker joins precede page release. No LLVM lowering, BPF compilation, verifier or JIT is exercised.

The [native records](px3-word-byte-swap-carry-20261010-01.native-records.csv) preserve operand/control keys, complete values, before/after flags and context, actual fault observations, timing and terminal verdicts. The [independent audit](px3-word-byte-swap-carry-20261010-01.audit.csv) records semantic checks and timing distributions. Designed unsafe-control differences are expected observations; passing their checks does not make that expansion equivalent.

Native 16-bit MOVBE is compared with MOV plus eight-bit word rotate and MOV plus AL/AH exchange. Every fault continuation skips conversion. Operands end at a mapped page boundary, start on its unmapped guard or cross into it; PTE checks and a kernel fault tracepoint establish those paths. Complete register values agree, including preserved upper bits and failed destinations. A following ADC observes live CF: mapped rotate changes the carry and its consumer for discriminating inputs, while native and exchange preserve them. Count-eight rotate OF is undefined; observed OF differences are recorded without an invented expected value.

Current assessment: equal swapped words do not establish equal live-flag consumers. AL/AH exchange works within this measured legacy-register shape, with no arbitrary register-allocation or memory-atomicity claim. All fault paths skip conversion; other CPUs and compiled replacements remain unmeasured. The retained boot watchdog notice and timing outliers are no instruction-cycle or replacement-overhead measurement.

The [producer report](../../../experiments/proto/archive/native-abi/word-byte-swap-carry/README.md) and [lesson](../../lessons/word-byte-swap-rotate-changes-carry.md) analyze the measured compiler obligation. Elapsed samples include dispatch, flag capture, fault bookkeeping and recovery; they supply no native/BPF overhead or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
