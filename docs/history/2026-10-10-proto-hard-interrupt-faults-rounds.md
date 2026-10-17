# Hard interrupt faults — retained report

Commands retain their original repository working-directory context.

## Original report

# Fault recovery inside a hard timer interrupt

Question: do real unmapped kernel loads recover from hard-interrupt context
without changing the inherited IRQ, preemption or RCU state?

Setup: a native test module allocates a `vmalloc` page and confirms its guard
is unmapped. Four addresses cover a nonzero word, a mapped zero, the guard,
and a word crossing into the guard with four readable bytes. A native MOV
uses stock `EX_TYPE_UACCESS`, initialized value `0x1122334455667788` and a
fault flag. Two Clang BPF v3 raw tracepoint components use either an untrusted
`timespec64.tv_sec` read through stock `bpf_rdonly_cast` or
`bpf_probe_read_kernel`. No kernel, verifier or JIT changes.

The same components run in preemption-disabled task context and real pinned
hard hrtimer callbacks on CPU 0. Each context tests three inherited RCU
levels, four addresses and 64 calls per address. Task programs finish before
the timer is armed, so this does not test program recursion. Native samples
compare IRQ state, preemption count and explicit RCU depth before/after the
native load and the complete compiled entry. Volatile compiled RCU reads
remain on either side of the studied load; saved instructions confirm that
order. The stock entry wrapper adds one explicit RCU level.

Result: real four-vCPU x86 KVM, 3,072 compiled reads, zero value/status/depth
errors, zero timeouts and zero recursion misses. There were 768 native task
calls and 768 actual hard timer callbacks, each invoking both components.

| Observation | Task | Hard timer |
|---|---|---|
| Native explicit RCU depths | 1/2/3 | 0/1/2 |
| Compiled before/after depths | 2/3/4 | 1/2/3 |
| Native IRQ-disabled samples | 0/768 | 768/768 |
| Native recovered faults | 384 | 384 |
| Compiled reads at guard/crossing addresses | 768 | 768 |
| Native load/entry boundary context changes | 0 | 0 |

Native faults retain the initialized value with flag 1. Typed compiled
reads return zero; the helper returns zero plus `-EFAULT`. Nonfaulting
values match. The typed component has 111 BPF instructions/526 JIT bytes;
the helper has 125/553, including context and result instrumentation.

What it teaches: inherited hard-interrupt protection does not establish
address validity. A recoverable kernel load can take its exception path
while IRQs are disabled and restore these measured entry states. This is
different from resolving a missing mapping through sleeping fault handling.
It also retains the earlier value/status differences. Boundary observations
do not establish every transient state inside the exception handler, NMI
support, concurrent reclamation, isolated timing or an eBPF kernel boot.

Run 01 rejected the first component with `-EACCES` before any test read or
timer arming: a 32-bit index check constrained a copy while the carried
register remained unbounded at the indexed result access. Run 02 uses an
explicit two-bit selector for this fixture's closed case set 0–3. This
changes no measured case and is not a general compiler repair or WK fix.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3 / GNU ld 2.42. Components: Clang 18.1.3; controller: C++ with
libbpf's C API. Image and BTF were read in place.

Raw: `results/px3-hard-interrupt-faults-20261010-02/` contains compressed
build/disassembly, serial, verifier logs, own objects, admitted machine
bytes and JIT disassembly. The admission failure remains in
`results/px3-hard-interrupt-faults-20261010-01/`. The committed
[CSV extract](../../experiments/proto/archive/native-abi/hard-interrupt-faults/measurements.csv) retains both runs' verdicts and all final
native/compiled context, count, value and status records.

```sh
python3 experiments/proto/archive/native-abi/hard-interrupt-faults/run.py --out results/px3-irq-fault-repeat
```
