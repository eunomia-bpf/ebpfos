# Kernel field and global writes

Status: scoped scalar-field design proven on two complete source-body pilots:
two stock admissions, two running in place, native-equal BusyBox output.
No rollout. Matching source: the 1,012-function `2d3e88d9f` canonical cohort.
The stock verifier's memory, lifetime and bounds checks remain unchanged.

## Authority and representation

Ownership supplies permission to change a particular field, not permission to
dereference an arbitrary address. The [architecture](../design.md) separates
these obligations:

1. A native entry or an acquired object supplies a live BTF pointer with its
   original type and lifetime. A layout recovered from integer bits supplies
   neither lifetime nor write authority.
2. The component contract identifies the fields that this component may
   mutate. During migration native implementations may still implement that
   same contract; a writer census alone does not prove exclusive ownership.
3. The publisher supplies immutable per-program declarations of native BTF
   type ID, byte offset and access width at `BPF_PROG_LOAD`. They are scoped to
   this program and the actual loaded kernel's BTF.
4. The program-type `btf_struct_access` callback checks the declaration and
   delegates member/width/type validation to the ordinary BTF walker.

The pinned L1 has this callback for component FENTRY, RAW_TRACEPOINT and
SYSCALL programs. It accepts only exact scalar fields of widths 1/2/4/8,
and rejects `MEM_RDONLY`, `PTR_UNTRUSTED` and nullable pointers. CAP_SYS_ADMIN
controls declarations. This is the existing program-type access interface,
not a new verifier rule. A grant cannot override a readonly pointer or make
a pointer-field store a scalar write.

For this pilot the reviewed permission input states which scalar fields the
two source functions may update. C++ resolves it against actual-image BTF.
That explicit pilot authority is not automatic ownership inference. The
production compiler must derive and review the same contract using the
component ownership analysis; `single_source_candidate` is not `owned`.

## What the compiler emits

The source LLVM loads and stores remain loads and stores. Preserve the
original address, width, volatile/atomic semantics and control flow. A
read-modify-write remains ordered with the source's other effects; do not
move it to a later writeback phase or copy the object into private storage.
The BPF backend emits ordinary BPF memory instructions on the same object.
The compiler emits the declaration data, while libbpf passes it to L1 before
checking and loading that exact program.

An independently verified global BPF subprogram can lose the actual caller's
pointer facts. When that contract cannot express a native borrowed argument,
the complete source body must be private in the checked native-context entry
and verified in that caller context. The opt-in borrowed-entry policy reuses
the existing checked-context path; it does not change register trust. The L1 context marshaller must
enter the same verified root with the original arguments. No cast, helper or
metadata assertion may upgrade an untrusted value. This pilot tests that
entry choice separately from field permission.

The declaration is necessary but not sufficient: a source-valid borrowed
root or trusted accessor result, caller-held lifetime, a nonnullable source
argument and the component's
synchronization protocol still matter. Permission neither acquires a lock
nor transfers a reference. Faulting after a visible write cannot be followed
by re-executing native code unless rollback restores the original state;
the first subset therefore contains no fallible service after a write.

## Globals and per-CPU globals

Native globals must remain the native storage. A BPF `.data` map copy would
change visibility and is excluded. A kernel `__ksym` scalar/array is normally
readonly memory; a struct-field declaration does not override that flag or
authorize raw-buffer writes. A struct global needs a lifetime-valid root,
the particular global's authority, and the same scalar-field declaration.

For scalar/array globals, L1 needs a narrowly authorized native storage
operation or a stock-verifiable writable buffer capability rooted in that
specific global. Its C++ authority table must restrict global identity,
offset, width and permitted operation. It cannot take a caller-supplied
integer address and turn it into writable kernel memory. No such general
global capability is implemented or proven by these field pilots.

Per-CPU globals additionally need `MEM_PERCPU`, a genuine current/selected CPU
projection and a CPU-stability contract matching the original operation.
Preserve preemption/IRQ state, atomicity and compiler ordering. The read-only
per-CPU pilots do not prove writable per-CPU storage. Field permission does
not authorize scheduler/preemption counters or IRQ state. These remain a
separate, unproven subset with native transitions counted.

## Scoped pilots

| Source function | Observed idioms | Writes | Native caller context |
| --- | --- | --- | --- |
| `bprm_stack_limits` | `kernel_field_write` | `linux_binprm.argmin` | Exec preparation owns the live binprm |
| `vm_stat_account` | `kernel_field_write` | `mm_struct.total_vm`, `exec_vm`, `stack_vm`, `data_vm` | MM accounting retains the caller's original synchronization |

Both are BusyBox-executed canonical roots with no other observed idiom and
no native import in their inlined source bodies. Their previous first
failures end at stores; that log ending alone is not a causal proof.
Check the original complete bodies, not replacement implementations.

Paired four-vCPU KVM evidence, using the same final objects:

| Declaration input | `bprm_stack_limits` | `vm_stat_account` |
| --- | ---: | ---: |
| Absent | Rejected | Rejected |
| Width 4 instead of source width 8 | Rejected | Rejected |
| Exact actual-image fields | Admitted | Admitted |

Both final programs run together: **4 + 42 = 46 compiled calls**, zero
fallbacks, native-equal BusyBox output, first divergence **−1**. No source-body
probe or per-call copy/writeback is used. The unchanged stock verifier checks
the ordinary stores and all original control flow. In the retained global
subprogram control, the binprm is `untrusted_ptr_linux_binprm`; even an exact
field grant rejects that store. Native-context verification preserves the
borrowed entry pointer without upgrading an untrusted value. The MM root
already used checked context because of duplicate native BTF record names.

This is a bounded source-valid execution demonstration. It does not exhaust
all argument values, concurrency states or write branches. Global readonly
storage is not tested as writable. Globals, pointer fields,
bitfield updates, atomics, allocation/RCU ownership and concurrent publication
are outside this first subset. [Pilot report](../../experiments/m2-busybox-set/WRITE-PILOTS.md)
retains the controls, source/entry identities and reproduction inputs.

## Implementation references

- `kernel/kernel/bpf/syscall.c`: `ebpfos_btf_struct_access` and load attributes.
- `kernel/kernel/trace/bpf_trace.c`: program-type access callbacks.
- `kernel/kernel/bpf/verifier.c`: ordinary BTF register access checking.
- `tools/componentizer/imports/cut_authority.cpp`: existing field declarations;
  only confirmed `owned` records produce load grants.
- `tools/componentizer/function_route/route_publish.cpp`: checked context and
  private callee entries, preserving source bodies and caller facts.
- `kernel/kernel/ebpfos/typed_entry.c`: native-context entry and epoch lease.

The existing mechanisms are inspected at the matching pin. Arena compat
isolates; it does not verify native kernel writes.
