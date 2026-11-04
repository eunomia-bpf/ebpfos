# Nofault reads inside inherited page-fault-disable scopes

Question: do native and compiled nofault reads preserve an inherited
page-fault-disable nesting count on both success and exception recovery?
Does hard interrupt context imply that the explicit count is nonzero?

Setup: a native module supplies explicit counts 0/1/2 around four addresses:
nonzero mapped word, mapped zero, confirmed unmapped `vmalloc` guard, and
an eight-byte word crossing the guard with four readable bytes. Each case
runs 64 times in task context and a CPU-0 pinned hard hrtimer. Task calls
hold one PREEMPT_RCU read scope without disabling preemption; timers run
while the interrupted task holds the requested page-fault count. Task calls
finish before timer arming, so compiled programs do not nest.

The native reader is `copy_from_kernel_nofault`, with destination initialized
to `0x1122334455667788`. Two stock raw tracepoint components use either
`bpf_probe_read_kernel` or an untrusted typed eight-byte read through
`bpf_rdonly_cast`. Volatile CO-RE reads of `current->pagefault_disabled`
surround each compiled read. Separate RCU observations check the stock
wrapper's extra level. Native boundaries compare the fault count, IRQ state,
preemption count and RCU depth. No kernel, verifier or JIT changes.

Result, run 02: real four-vCPU x86 KVM, 1,536 native reads and 3,072 compiled
reads, including 1,536 compiled reads from 768 actual hard timer callbacks.
There were 768 native EFAULT returns and 1,536 compiled reads at unmapped or
crossing addresses. All count, context, value/status checks pass; no timeouts
or recursion misses. Every reader preserves inherited counts 0/1/2, and
leaving the native outer scopes restores the ioctl's entry count of zero.

| Native boundary observation | Task | Hard timer |
|---|---|---|
| Explicit page-fault-disable count | 0/1/2 | 0/1/2 |
| `in_atomic()` | false at every count | true at every count |
| `faulthandler_disabled()` | false/true/true | true/true/true |
| IRQ-disabled samples | 0/768 | 768/768 |
| Load or compiled-entry context changes | 0 | 0 |

Faulting typed reads return zero without a status; the helper returns
zero/`-EFAULT`. The native copy returns `-EFAULT` and its destination reads
as `1` in this image. Successful values match. Including instrumentation,
the typed component has 154 BPF instructions/674 JIT bytes; the helper has
168/738. These sizes are not isolated load timings.

Run 01 executed all the same reads and preserved every measured count, but
failed 12 native case checks (768 comparisons): the fixture incorrectly
expected the failed copy destination to retain its initializer, as the
previous prototype's hand-written MOV did. Run 02 records native status and
validates data only after success. Actual image disassembly shows the native
copy's fault path stores RAX before returning EFAULT; `1` is an observation,
not a promised failure value.

What it teaches: explicit page-fault-disable nesting, inherited interrupt
protection and a non-sleepable verifier entry are separate facts. Ordinary
field observations do not become verifier scope tokens. The native helper
balances its local count on either exit; the measured compiled paths preserve
inherited ownership. Failed native copy output cannot reuse a raw MOV's
contract. Boundary samples do not prove transient handler states, NMI,
scheduling under disabled faults, reclamation safety or general translation.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. Components and C++ libbpf controller:
Clang 18.1.3. Image and BTF read in place. Reproduce with
`python3 archive/experiments/proto/archive/native-abi/nested-pagefault-scopes/run.py --out results/<new-run>`.

Raw: `results/px3-nested-pagefault-scopes-20261010-01/` (failed native oracle)
and `results/px3-nested-pagefault-scopes-20261010-02/` (corrected oracle).
Both retain compressed serial, build, verifier, object and machine evidence;
run 02 also retains its native module and native-copy disassembly in the build
log. [Key CSV](measurements.csv) contains both runs' complete case records and
verdicts. Raw remains retained.
