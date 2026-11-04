# Measured GS values and the remaining typed-origin obligation

Raw run: `results/proto-percpu-gs-origin-20261011/`. All three guests used
`qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024`. This run studies
native machine values and eight deliberately small verifier controls, with
no whole-image compile/load batch and no timing study.

## Native address observations

The native carrier was the retained `b809cfaaf37b-dirty` Linux image, version
7.1.8, build #63, GCC 13.3.0 / binutils 2.42. This older test image is used
only for native instruction observations, separately from verifier admission.
`guests.csv` records the actual versions, image paths and hashes. The module
build reused the compressed headers from
`results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz`;
the images, canonical IR and BTF were never copied. Its private `DEFINE_PER_CPU`
slot lives in Linux's original per-CPU allocations, rather than a replacement
array. Nothing writes GS base or CR4.

For 16 rounds on each of four online CPUs, the task sets its CPU affinity and
disables preemption while observing the slot. Each sample stores a unique
value in that private slot, then compares its original template address,
selected address, GS-relative loaded value and machine base/delta. All 64
cases, all 64 available RDGSBASE reads, module insertion/removal and affinity
restoration pass. Each sample retains preempt count 1. `native.csv` contains
every observation; `native/kernel.log.gz` contains the actual source records.

The relations hold in every sample:

* `GS base == RDGSBASE == this_cpu_off == __per_cpu_offset[cpu]`.
* `this_cpu_ptr(&proto_value) == &proto_value + GS base`, modulo 64 bits.
* Ordinary LEA and GS-prefixed LEA both return `&proto_value`, which differs
  from the selected slot. A GS-relative MOV loads the selected slot's value.

For example, CPU 0's template is `0xffffffff9e759b18`, GS base is
`0xffff8c5ae04d3000`, and the selected slot is `0xffff8c5a7ec2cb18`.
The addresses are run observations, not fixed architecture constants.
`module-disassembly.log.gz` confirms the actual bytes `65 49 8d 34 24` for
the GS-prefixed LEA and `f3 48 0f ae c8` for RDGSBASE. The ignored prefix is
present in the executed module; it was not removed by the assembler.

GS base is thus the relocation delta in this Linux setup. It is not the
address of a particular object, and treating it as a bounded section address
would change the address and its claimed extent. LEA with a GS prefix does
not provide the missing addition. This observation does not exclude every
possible one-instruction producer; it rejects this concrete candidate.
RDGSBASE availability also depends on the CPU feature and CR4 enable bit;
both were present in this guest. IRQ exclusion, NMI entry and migration of
retained pointers were not studied again here.

## Landed store-rule controls

The two load guests used Linux 7.1.8 #1, built with Clang/LLD 18.1.3, from
`.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage`. This is the
retained stock-analysis image with U's landed generic field-store checks,
kernel commit `094d11884`, without changed budgets or the private execution
fixture. Its hash is in `guests.csv`. The standalone C++ loader uses libbpf's
C BTF API, reads this guest's BTF, and authors the controls directly as BPF
instructions. It does not rewrite compiler-emitted bytecode.

The actual record is `rcu_data`, BTF type 41732, size 528, with its four-byte
`cpu` field at offset 520. The `this_cpu_off` slot is eight bytes. Every load
uses a syscall program, sleepable and component flags, and a global function
record. An authority row, when present, belongs to function #0 and covers
only the stated four-byte interval. These are **scalar field store controls**,
not a new experiment on storing pointer values into pointer fields.

| Control | Slots | Verdict | Terminal reason |
|---|---:|---|---|
| Template → `bpf_this_cpu_ptr` → read `cpu` | 6 | Admit | Typed selected object |
| Same selection → authorized store `cpu` | 6 | Admit | Correct field grant |
| Same store, no grant | 6 | Reject, EACCES | Field authority missing at 520 |
| Direct template read | 5 | Reject, EACCES | Per-CPU template cannot be dereferenced directly |
| Template + loaded scalar delta | 10 | Reject, EINVAL | Unbounded arithmetic on `percpu_ptr_` |
| Already selected object + delta | 11 | Reject, EINVAL | Unbounded arithmetic on `ptr_` |
| Store at 528 with grant for 520 | 6 | Reject, EACCES | Field authority missing at 528 |
| Store at 528 with grant for 528 | 6 | Reject, EACCES | Access beyond `rcu_data` |

`admission.csv` records all verdicts, offsets, grants, processed instructions,
states and terminal messages, citing each compressed verifier log. The first
seven attempts are in `landed/`. The final bounds control is in `bounds/`:
the first out-of-record attempt stopped at authority, so one focused follow-up
put the grant at the attempted offset to reach the independent bounds check.
No original controls needed to be rerun. All loads finish with a complete
verifier summary under the unchanged 1,000,000-instruction processing limit.
None consumes more than six processed instructions or any explored states.

Each log also reports an undetermined `void *ctx` BTF argument size at entry.
This is not the terminal rejection: neither admitted control uses its context,
and both actually load successfully. The already-selected-plus-delta case is
an intentionally wrong-address negative control; only the template-plus-delta
case models Linux's address arithmetic. No BPF program is executed, including
the admitted store: the experiment does not alter `rcu_data`. `executed=0` is
recorded in each raw verdict and `summary.csv`.

The two admissions reproduce previously known typed selection/read and field
grant behavior under the landed image. They are not new WK admissions. The
arithmetic failure measures the missing origin relation: a scalar delta and
a template symbol do not automatically yield a bounded typed object to the
stock verifier. A field grant neither establishes that relation nor changes
object bounds. A future KOperation contract must bind its actual machine
result to the source object, CPU selection, bounds and preserved lifetime
conditions; this study registers no such operation or verifier type producer.
U owns the decision and implementation. It establishes neither a compiled
per-CPU kernel closure nor general object-lifetime safety.

## Evidence retention

All guest outputs and serial streams, module disassembly, build output,
module/loader binaries and source snapshots are compressed under the raw
path above. `typing.initial.cpp.gz` retains the seven-control source;
`typing.final.cpp.gz` retains the focused bounds addition. The original
`run.py.gz` records the initial invocation; `run.final.py.gz` adds the third
guest for reproduction. The native module produced the expected out-of-tree
taint notice. None of the three captured kernel logs reports a warning,
Oops, BUG or watchdog failure. Recorded module and loader commands return zero. No failed
guest output was discarded.

The four adjacent CSV files total 14,104 bytes. `publication-work.tar.gz`
retains the prototype's own scratch files and symlinks without following
links to shared assets. Compressed raw remains; redundant scratch may be
removed only after this analysis and these extracts are pushed.
