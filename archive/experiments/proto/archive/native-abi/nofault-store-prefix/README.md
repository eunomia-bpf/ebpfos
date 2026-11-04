# Nofault stores across a kernel guard page

Question: which mapped destination bytes survive a faulting kernel store or
bulk copy, and can stock BPF read typing or the user-write helper supply the
same operation while preserving task and interrupt context?

Setup: a native module confirms a mapped `vmalloc` page followed by an unmapped
guard. Destinations have 0–24 writable bytes before that guard. Four native
exception-table MOV stores use widths 1/2/4/8; bulk copies request 15/24 bytes.
The bulk control compiles the C store body from `kernel/mm/maccess.c` locally,
using stock `__put_kernel_nofault` macros and page-fault scopes; it does not call
the unexported core function. The measured instructions retain its 8/4/2/1
sequence. A separate Clang BPF component deliberately calls
`bpf_probe_write_user` with these kernel destinations. Each operation starts
with its own 32-byte destination reset to `cc`, and sources contain `40..5f`.
Each variant/case runs 16 times in task and real hard hrtimer context, with
inherited page-fault-disable count 0/2. One compiled program is attached at a
time, and task calls finish before timer arming. Verifier, JIT and image are
unchanged; no whole-image batch ran.

Result: the successful four-vCPU x86 KVM run delivered 9,600 native calls,
9,600 compiled negative-control calls and 4,800 hard timer callbacks. All
per-call completed-prefix, outside-range, helper-buffer and context checks
pass. There are no timeouts or recursion misses. Native store boundaries and
whole compiled entries preserve IRQ, preemption, RCU and page-fault counts;
volatile compiled count/RCU reads also bracket the helper.

| Native operation | Calls | EFAULT calls | Failed calls retaining a completed prefix | Retained prefix bytes |
|---|---:|---:|---:|---:|
| MOV 1 byte | 1,600 | 64 | 0 | 0 |
| MOV 2 bytes | 1,600 | 128 | 0 | 0 |
| MOV 4 bytes | 1,600 | 256 | 0 | 0 |
| MOV 8 bytes | 1,600 | 512 | 0 | 0 |
| Bulk 15 bytes | 1,600 | 960 | 448 | 4,480 |
| Bulk 24 bytes | 1,600 | 1,536 | 1,024 | 12,288 |
| Total | 9,600 | 3,456 | 1,472 | 16,768 |

A 15-byte copy with 12 writable bytes retains 12 source bytes; a 24-byte
copy with 12 writable retains eight. No mapped changes beyond the completed
prefix appear in any of the 600 final native snapshots, including crossing
single MOV stores. Snapshots record the last of 16 repetitions; the CSV's
`extra` and weighted `partial_fault_bytes` describe those snapshots, rather
than an observation after every failing instruction. This is no proof of
architectural store atomicity, concurrent observation or other machines.

All six helper components admit, but write no kernel bytes: 4,800 task calls
return `-EFAULT`, and 4,800 interrupt calls return `-EPERM`. Linux checks
interrupt context before its user-address copy. A separate direct store
through `bpf_rdonly_cast` rejects with `-EACCES` / `only read is supported`.
Read typing supplies no kernel write authority. Each instrumented helper
component has 89 BPF instructions and 447 JIT bytes (one-byte case) or 450
(others); these sizes include bookkeeping. No isolated store cost was timed.

What it teaches: a failed bulk store leaves earlier stores committed. A
compiler must preserve store widths, order, memory effects and exception
continuations; a common error status cannot supply rollback. The user-write
helper is an unsuitable kernel-store substitute, despite stock admission.
This native source-body control does not implement a store KOperation or a
fully compiled copy routine, and does not test NMI, MMIO or page reclamation.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. BPF v3 and the C++ libbpf C API
controller use Clang 18.1.3. Image and BTF were read in place. Reproduce:
`python3 archive/experiments/proto/archive/native-abi/nofault-store-prefix/run.py --out results/<new-run>`.

Raw and analysis: `results/px3-nofault-store-prefix-20261010-01/` is a host-only
failed module build, with commands and compressed build log. An attempted
private core-function call referenced unexported `__x86_indirect_thunk_nt_rax`
at modpost; it never reached KVM or registered a probe. The successful
`results/px3-nofault-store-prefix-20261010-02/` uses the local copy body above
and retains compressed build/module/disassembly, serial, verifier logs, own
objects, admitted bytecode/JIT and JIT disassembly. [Key CSV](measurements.csv)
analyzes both runs: one build-failure row, 1,200 native/compiled case rows with
full native/helper destination snapshots, admission/size records and final
verdict (1,227 records, 211,118 bytes). Both raw directories remain retained.
