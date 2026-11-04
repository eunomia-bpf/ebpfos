# Nofault stores through read-only and writable aliases

Question: does a mapped, readable kernel address suffice for a nofault store,
and does a writable alias of the same physical page change that answer?

Setup: a native module allocates one page and uses stock `vmap` to make
separate PAGE_KERNEL and PAGE_KERNEL_RO mappings. It checks present 4-KiB
page-table entries, equal physical page numbers, different write bits and
CR0.WP enabled. Each ioctl uses a fresh pair of mappings. Native MOV stores
of 1/2/4/8 bytes and bulk stores of 15/24 bytes run at eight alignments,
wholly inside the mapped page. The bulk control compiles Linux maccess's C
store body locally with stock exception-table macros; it does not execute
the unexported core function. Before each store, the writable alias resets
a 32-byte window to `cc`; sources contain `40..5f`. Native observations and
the compiled eight-byte `bpf_probe_read_kernel` reader always use the
read-only alias, including after stores through the writable alias.

Each variant/alias/alignment runs 16 times in task and real hard hrtimer
context with inherited page-fault-disable counts 0/2. Task calls finish
before timer arming; CPU 0 runs all calls. One instrumented reader remains
attached, with its measurements cleared between ioctls. The test uses the
existing image, stock verifier and JIT. No whole-image batch ran.

Result: a real four-vCPU x86 KVM guest delivered 6,144 native stores, 6,144
compiled reads and 3,072 hard timer callbacks. All per-call status, complete
32-byte destination, helper-value and context checks pass. Each store size
has the following measured counts:

| Native operation | Writable-alias stores succeeding | Read-only-alias stores returning EFAULT | Successful compiled reads through read-only alias |
|---|---:|---:|---:|
| MOV 1 byte | 512 | 512 | 1,024 |
| MOV 2 bytes | 512 | 512 | 1,024 |
| MOV 4 bytes | 512 | 512 | 1,024 |
| MOV 8 bytes | 512 | 512 | 1,024 |
| Bulk 15 bytes | 512 | 512 | 1,024 |
| Bulk 24 bytes | 512 | 512 | 1,024 |
| Total | 3,072 | 3,072 | 6,144 |

Every read-only store leaves the full window unchanged, including bulk
copies that fault at their first store. Every writable-alias store produces
the expected pattern visible through the read-only alias; bytes outside its
range remain `cc`. All helper reads return zero status and the observed
eight bytes. There are no timeouts or recursion misses. Native store and
compiled-entry boundaries preserve IRQ, preemption, RCU and page-fault count;
volatile compiled count/RCU reads bracket the helper. Outer ioctl scopes
restore count zero. The reader admits at 86 BPF instructions / 397 JIT bytes,
including bookkeeping; no isolated access timing was measured.

What it teaches: physical page identity and successful reads do not establish
that a store through a particular virtual address can succeed. Exception
recovery must handle permission faults as well as unmapped pages. Redirecting
a store to a writable alias would change its status and memory effects.
Read-only mapping permissions also do not make the underlying bytes immutable
when another writable mapping exists. This control implements no BPF store
KOperation and tests no permission transitions, TLB races, NMI, MMIO,
cross-page stores or other architectures.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. BPF v3 and C++ libbpf C API
controller: Clang 18.1.3. Builds have no warnings. Image, BTF and libbpf
archive were read in place. Reproduce:
`python3 archive/experiments/proto/archive/native-abi/nofault-store-permissions/run.py --out results/<new-run>`.

Raw: `results/px3-nofault-store-permissions-20261010-01/` retains compressed
module/build/native disassembly, own BPF object, serial, verifier logs,
admitted bytecode/JIT bytes and JIT disassembly, plus commands and summary.
This README analyzes that run; its neighboring [key CSV](measurements.csv)
contains all 384 native and 384 compiled case records, mapping permissions,
admission/size, recursion and final verdict (784 records, 113,362 bytes).
The buffers and read values in each case record are the final sample of 16;
aggregate error counters check every repetition. Raw remains retained.
