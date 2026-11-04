# Recoverable kernel reads in NMI context

**Question.** Can a stock-JIT untrusted typed read recover from a real kernel
page fault during NMI, preserving live caller/callee locals and the interrupted
fault-address register? Earlier typed-read and nofault-copy prototypes excluded
NMI; earlier compiled NMI bodies used valid trusted pointers.

**Setup.** Three separate four-vCPU KVM guests run a native Linux exception-table
load, a C++ BPF typed load, or a C++ BPF `bpf_probe_read_kernel` call. Each guest
sends 64 self-addressed APIC NMIs per CPU at ten addresses: mapped nonzero,
mapped zero, an unmapped guard page, and seven eight-byte loads crossing into
the guard. Sixteen caller words and sixteen callee words remain live across
each read; the callee also checks the caller's words through a pointer.

**Result.** The final guests complete 7,680 NMIs, including 6,144 faulting reads,
with zero local, context, delivery, recursion-miss or fault-register restoration
errors. Each reader completes 512 successful and 2,048 faulting reads. Stock
admission uses the unchanged 1,000,000-instruction work limit.

| Reader | On successful reads | On faults | BPF instructions / JIT bytes |
|---|---|---|---|
| Native exception-table MOV | Loaded value, flag 0 | Old sentinel, flag 1 | — |
| Untrusted typed field load | Same loaded value | Zero, no fault result | 534 / 2,655 |
| Kernel probe helper | Same loaded value, status 0 | Zero, `-EFAULT` | 540 / 2,667 |

**What it teaches.** This small compiled function can recover from kernel reads
that fault in NMI. Recovery safety does not make the typed load a faithful
replacement for a source instruction whose old destination or fault flag is
observable. Linux's native NMI entry/return restores CR2, the register containing
the last page-fault address; compiling that protocol remains necessary.
This is a bounded function with a private live allocation, no active outer BPF
instance, and no second NMI queued during the read. It establishes neither
general NMI entry nor same-CPU nested execution, reclamation or sleeping calls.

The first attempt rejected a void callee that left a caller-stack pointer in
BPF's return register. An explicit, consumed scalar local-check result fixes
this fixture. The next attempt admitted but its controller stopped before
attachment after assuming only one map. Both attempts are retained in the
[analysis](analysis.md), [attempt CSV](attempts.csv) and
[new return-register lesson](../../../../../archive/lessons/void-subprogram-return-register.md).
[Cases](cases.csv), [admission and sizes](programs.csv), [summary](summary.csv).

Raw: `results/proto-nmi-faulting-read-20261011-{01,02,03}/`, compressed and
retained. Image read in place: Linux 7.1.8-00269-gb809cfaaf37b-dirty #63,
GCC 13.3.0/GNU ld 2.42; BPF and controller Clang 18.1.3, QEMU 8.2.2.
The verifier, JIT, budgets and kernel image were unchanged.

Reproduce from the repository root, with a fresh output directory:

```sh
python3 experiments/proto/archive/native-abi/nmi-faulting-read/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/nmi-faulting-read/extract.py --raw results/<fresh-run>
```

To regenerate the published CSVs, pass the three named raw directories as
successive `--raw` arguments, with the successful run last.
