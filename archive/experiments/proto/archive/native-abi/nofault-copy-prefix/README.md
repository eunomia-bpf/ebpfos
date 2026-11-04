# Partial kernel nofault copies across a guard page

Question: when a kernel copy faults after some loads succeed, does a compiled
call to `bpf_probe_read_kernel` preserve the native destination effects and
inherited page-fault-disable count?

Setup: a native module allocates a `vmalloc` page, confirms its following
guard is unmapped, and writes a distinct byte pattern into the last 64 bytes.
Copies request 8, 15 or 24 bytes, with 0–24 readable bytes before the guard.
A 32-byte destination starts filled with `cc`. Native
`copy_from_kernel_nofault` and a Clang BPF component calling the stock helper
run 16 times per case, in task and real hard hrtimer context, at explicit
page-fault-disable counts 0/2. One compiled program is attached at a time;
task calls finish before timer arming. Image, verifier and JIT unchanged.

Result: one real four-vCPU x86 KVM run, 4,800 native copies, 4,800 compiled
helper copies and 2,400 hard timer callbacks. Each reader returns `-EFAULT`
on 3,008 calls. All success-data, completed-native-prefix, helper-zeroing,
write-boundary and context checks pass. There are no recursion misses or
timeouts. Every reader preserves count 0/2; the ioctl's outer scopes restore
count zero. Native load and complete compiled-entry boundaries preserve IRQ,
preemption and RCU state. Volatile compiled count/RCU reads surround the helper.

| Requested bytes | Calls per reader | EFAULT calls per reader | Failed calls with native completed prefix | Prefix bytes erased by helper |
|---|---:|---:|---:|---:|
| 8 | 1,600 | 512 | 0 | 0 |
| 15 | 1,600 | 960 | 448 | 4,480 |
| 24 | 1,600 | 1,536 | 1,024 | 12,288 |
| Total | 4,800 | 3,008 | 1,472 | 16,768 |

Native completed prefixes match the image's 8/4/2/1-byte load sequence.
For example, requesting 15 bytes with 12 readable preserves 12 source bytes;
requesting 24 with 12 readable preserves eight. The faulting word may also
change the destination: in the latter case it repeats the first copied word.
Its bytes are recorded, without prescribing them as an error contract.
The helper clears the entire requested range on error. All bytes beyond the
requested length retain `cc` for both readers. Destination snapshots differ
on all 3,008 failed copies and match on every successful copy.

What it teaches: matching status and inherited execution state does not
establish matching memory effects. A bulk nofault helper substitution would
erase completed native writes if the source observes them after failure.
An instruction-level exception-table lowering must preserve load width,
completed stores and the failing instruction's exact continuation. Neither
matching a fault status nor returning a zero value supplies that behavior.
This measures small copies in a fixed image; it does not prove other
architectures, transient handler states, NMI, concurrent reclamation or a
fully compiled Linux copy routine. The helper implementation is native Linux.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. BPF v3 components and C++ controller:
Clang 18.1.3, libbpf C API. Each instrumented component is 142 BPF instructions
and 627 JIT bytes; no isolated copy timing was measured. Clang emitted an
unroll warning for each byte-inspection loop; stock admission handled the
remaining bounded loop. Image and BTF were read in place. Reproduce with
`python3 archive/experiments/proto/archive/native-abi/nofault-copy-prefix/run.py --out results/<new-run>`.

Raw: `results/px3-nofault-copy-prefix-20261010-01/` retains compressed build,
module and native-copy disassembly, serial, verifier logs, own objects,
admitted bytecode/JIT bytes and JIT disassembly. [Key CSV](measurements.csv)
contains all 600 native/compiled case records, full 32-byte destination
snapshots, admission/size records and final verdicts (613 records, under 1 MB).
Raw remains retained. A report label was corrected using the saved serial;
the guest execution and measured source were unchanged.
