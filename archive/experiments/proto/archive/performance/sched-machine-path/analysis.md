# Instruction attribution, without new timing

The operator stopped timing work. Preparation already present was committed
and pushed as `9a9991184` before this review. This experiment reads code and
checks admission and binding; it reports no new elapsed-time result.

Raw `results/proto-sched-machine-path-20261016-01/` contains commands,
compressed verifier/serial logs, complete translated BPF and JIT bytes,
full matching native ELF disassembly, complete caller bodies and boundary
bodies. `base/` and `scan/` are load-only KVM guests; `context/` loads both in
the non-sleepable replacement context without invoking them. `switch2/` runs
RT's BusyBox workload with both changed copies and no observers. `switch/`
retains the earlier logging failure. `work/` contains derived component
inputs and executables, not copies of canonical whole-kernel IR/BTF/images.
[Identities](identities.csv) fixes the cohort. Compiler/LLVM 18.1.3; execution
image Linux 7.1.8 #6, the unchanged existing x86 BPF JIT and verifier.

The cohort is RT's exact 137 original bodies, 18 support functions and one
load driver, with 372 writer rows. It is not WK's newer 233/827 own-admitted
scheduler set; the newer cut refuses three previously measured lock bodies
before verification on typed native-write contracts. The prior
[WK readback](../sched-lock-body-cost/latest-WK-readback.csv) retains that
scope. No whole-image batch was run.

| Original function | Native instructions | JIT instructions | Main difference |
|---|---:|---:|---|
| cputime_adjust | 61 | 177 | limb multiply, 64-round divide, saved values, guarded reads |
| balance_push_set | 39 | 86 | per-CPU helper, IRQ calls, forwarding calls, guarded reads |
| double_rq_lock | 28 | 76 | per-CPU instruction operands, spills, checks, memory ALU expansion |
| sched_cpu_starting | 16 | 51 | per-CPU helper, two guarded globals, constant division |
| prio_changed_stop | 7 | 28 | NULL/range checks, sign extension, frame |
| nr_running / nr_iowait / nr_context_switches | 25 each | 66 each | two outlined scans per loop iteration, per-CPU helper, guarded reads |
| arch_cpu_idle_prepare | 3 | 8 | stock frame, NOP3, second ENDBR |

These are static counts, not executed counts or cycles. Every opcode, byte
and offset is in the before/after instruction CSVs. The classified versions
reuse RT's independently published correspondence where instruction index,
mnemonic and length match; original raw bytes remain visible. Full caller
argument-preparation windows and native boundary instructions are committed
separately. Arithmetic regions correspond to one native MULQ/DIVQ, rather
than pretending that register allocation gives one-to-one instructions.

The actual path is an unchanged native CALL, native ENDBR, one E9 at its
patch slot, then the checked JIT body. [Entry bytes](entry-code.csv) verifies
all 270 native jumps and 270 JIT prefixes across two copies against their
actual exported addresses. There is no per-call activation lookup, lock or
atomic. Source-required lock/preemption operations remain. The empty hook's
extra NOP3, PUSH/MOV frame, second ENDBR and LEAVE are five instructions.
Native CALL costs do not determine dependent loads, branch misses, DIV or
instrumentation costs. Old unpaired observer spans are not body timings and
cannot establish a +120 ns compiler penalty by themselves.

`cputime_adjust` has four argument-preserving copies in both versions.
Its two native lock operations are also shared source work. Compiled
multiplication occupies 38 static instructions including operand setup;
the divider's 28-instruction loop executes 25–28 instructions per round for
64 rounds on its wide path. Seven spill/reload pairs, three read guards and
two NULL guards add work. Native unlock is a tail jump; BPF calls and returns.
RT's [concurrent review](../../../../../../experiments/rt-live/machine-code-analysis.md) integrates
word-sized product and constant-divisor improvements; P's `d35546148` adds
the guarded zero-high divide. Those are separate executions, not changes
claimed for this already-lowered original object. No native arithmetic
substitute or project-specific JIT is introduced here.

The CPU sum loops calculate a bit index and the same expression plus one
in separate pure helper calls. A generic compiler pass proves identical
operands, dominance, expression structure, flags and lossless truncation,
then shares the result. It proves the low-byte search by splitting the
low seven bits into 128 cases while leaving all higher 57 bits unconstrained.
LLVM simplification and KnownBits must prove each complete result constant;
this covers all 64-bit inputs, not 128 sampled words. Rewritten code computes
`TZCNT((freeze(word) & 127) | 128)` and adds one where required. The existing
`tzcnt64` instruction has its normal 34-instruction proof; normal descriptor
binding confirms its unsigned-word prototype. No descriptor means the old
integer lowering. An authoritative missing binding overrides stale
environment IDs. Source loads, stores, NULL guards, writer rows and bounded
loop control remain unchanged.

Five shared pairs and thirteen proved expressions remove thirteen reachable
support functions. In each CPU sum root, two scalar calls disappear per
iteration, the bitmap spill disappears, and one per-CPU pointer helper call
remains. The two removed callees contained 36 and 35 static instructions,
including frames. Root size alone misses this saving: nr_iowait/nr_running
remain 235 bytes; nr_context_switches becomes 239 from 240. Total JIT shrinks
1,318 bytes. [Admissions](admissions.csv): original 18,001 versus changed
44,342 verifier instructions, both below the unchanged 1,000,000 limit.
Both syscall and replacement contexts admit with all 372 writer rows.

RT's observers performed hash-map operations, probe reads, task/epoch
queries and timestamp work on every observed call. Default activation now
attaches none; `--observe` / `RT_OBSERVE_CALLS=1` explicitly restores them.
The successful [journal](journal.csv) has 135 bound together, whole-set
switch/rollback/cancel and zero errors; source BusyBox blocks pass. The
6000 interval-query records contain source return values, not new elapsed
timings. With zero observers this run establishes no per-function hit count
or additional differential. It does not prove the few-nanosecond target.

The first switch attempt returned -ENOSPC on both loads because verbose
verifier output filled its 16 MiB log exactly, not because proof exceeded a
budget. Statistics-only log level 4 resolves it without raising a limit or
buffer; two real replacement loads then pass. The runner now reports a
controller failure before attempting to read a missing summary. Earlier
host setup failures (missing libbpf include, reused guest directory, path
colliding with a binary) invoked no source body. Final integration syntax,
11 full-word/binding controls, nine sharing controls/exclusions and twelve instruction/constant
fallback controls pass. The existing cttz suite passed 12 supported/four
unsupported shapes and 279,152 host value cases before the final constant
fold; these host checks are not execution claims.

Remaining checked boundaries and exact next changes are in the
[handoff](handoff.md). They are not silently deleted: RT's direct-forwarder
experiment actually rejects lost trusted-pointer origin, and the memory
guards protect real safety properties. Stock JIT frames remain stock.

The cited raw output has been retired after its analysis/extract were pushed;
[cleanup receipt](cleanup.md) retains paths and counts.

Later [direct instruction readback](../../../../../../experiments/proto/archive/performance/sched-pointer-order-lowering/verifier-limit.csv)
confirms this retained RT image also has the historical2048-subprogram cap
(`add_subprog` at `ffffffff8151c602`), versus upstream parent256.
The earlier unchanged-limit loads are diagnostics on that existing baseline,
not an upstream-limit replay;143/156 functions are below256 but that count
alone is not replay evidence. No earlier latency or admission is recast.
