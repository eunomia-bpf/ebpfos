# Type producer contracts, 2026-10-07

This step refines the three open designs against the pinned source and stock
contracts: [per-CPU](../../docs/idioms/per-cpu-pointers.md),
[RCU](../../docs/idioms/rcu-protected-pointers.md) and
[user copies](../../docs/idioms/user-copies.md). **No new function is admitted
or running.** The audit selects smaller candidates and records the missing
CPU-context, lifetime and fault representations. There is no rollout,
native-object import, opaque service, source rewrite or verifier change.

## Original-source dependency audit

Source: Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, original linked IR
SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
saved raw BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The replaced shared ELF and current kernel checkout do not supply these facts.

The initial `llvm-extract --recursive --func=...` projection discarded
global definitions. Its six storage errors were extraction artifacts:
`kernel_fpu_allowed`, `this_cpu_off`, `__preempt_count` and `vm_zone_stat`
are defined in the original module. That audit is superseded and retained
under `function-only-projection-summary.json`; it is not a source-closure
failure count.

The new read-only C++/LLVM/libbpf
[audit](type_contract_audit.cpp) traverses original instruction operands,
global initializers and aliases. It records used storage, exact BTF VAR/type
chains and DATASEC membership, source calls, indirect sites and original
inline/module assembly. It never changes IR or produces authority. Global
initializer references are included conservatively; address-referenced
functions are not necessarily dynamically reachable callees. Inline assembly
is recorded, not treated as decoded or closed.

| Candidate | IR/data dependency functions | Defined storage | Assembly sites | Current obligation |
| --- | ---: | ---: | ---: | --- |
| `irq_fpu_usable` | 1 | 2 | 3 | Actual CPU-local boolean/counter reads |
| `rcu_is_cpu_rrupt_from_idle` | 1 | 2 | 2 | CPU-local context-tracking state and offset |
| `get_task_cred` | 1 | 1 | 7 | RCU/preemption state, reference CAS, assembly call |
| `check_zeroed_user` | 1 | 0 | 7 | Address limit, SMAP, fence, faulting loads/fixups |
| `_copy_from_user` | 1 | 0 | 5 | Address limit, SMAP, alternative copy and fixups |
| `__legitimize_mnt` | 5,283 | 6,070 | 11,740 | Broad lock/data dependency expansion |
| `memdup_user` | 5,283 | 6,070 | 11,740 | Allocation/copy/free dependency expansion |
| `strndup_user` | 5,283 | 6,070 | 11,740 | String/copy/allocation dependency expansion |

The last three conservative expansions each contain 221 function declarations,
51 storage declarations and 1,052 indirect call sites. These are dependency
inventory sizes, **not measured callee-closure sizes or admission counts**.
Their globals pull in initialized tables and address-referenced bodies;
resolving actual targets is still required. A small direct-call census alone
does not justify cutting those dependencies.

The two per-CPU candidates have no source-level call or storage declarations
in their original dependency graphs. Re-extraction explicitly retaining both
actual storage definitions lets the existing C++ closure selection succeed.
Both still fail MC lowering with `unsupported closure instruction; original
asm retained`. No GS access was replaced by synthetic CPU state.

`get_task_cred`'s assembly contains `call preempt_schedule_thunk`.
`_copy_from_user`'s alternative section contains `call rep_movs_alternative`.
Neither call appears in the LLVM direct-call graph. The user candidates'
IR dependency selection succeeds but MC lowering rejects; a one-body IR
graph is not a complete decoded-machine closure. No exception path or
alternative was discarded to obtain a loadable object.

## Stock contracts and end-state obligations

The saved pinned `kernel/bpf/helpers.c` and `kernel/bpf/verifier.c` establish
these facts. They are source analysis, not new execution evidence.

* Per-CPU selectors consume `ARG_PTR_TO_PERCPU_BTF_ID`. Non-struct selection
  yields sized `PTR_TO_MEM`; ordinary struct selection yields `PTR_TO_BTF_ID`,
  with `MEM_RDONLY` folded away without granting writes. Allocated CPU-local
  structs have separate `MEM_ALLOC | MEM_RCU` handling. `current_task` is a
  pointer-valued VAR in `.data..percpu`; selecting its eight-byte slot cannot
  create authority for the `task_struct` pointer stored inside it.
* Stock kernel-symbol resolution obtains actual kernel storage and its
  per-CPU DATASEC relation. This is not an end-state storage producer.
  `bpf_percpu_obj_new` supplies allocated per-CPU structs but restricts them
  to scalars without special fields; it is not a general pointer-slot
  solution or permission to omit the allocator's compiled closure.
* RCU protection is verifier state keyed to special kfunc IDs. At outermost
  unlock, `MEM_RCU` register/spill/iterator states become untrusted. Compiling
  an ordinary function with the same name does not establish that state.
  Actual publication, protection, reference escape and reclamation must
  remain compiled code with sound stock-compatible contracts.
* The user-copy helper's user address is `ARG_ANYTHING`. Scalar addresses
  are legal operation inputs without gaining direct-memory authority;
  conversely, direct BTF access through `MEM_USER` is rejected. Linux's
  uncopied count and retained prefix differ from the helper's whole-buffer
  zeroing and `-EFAULT` after a partial fault. Fault instructions, SMAP,
  exception tables and alternative callees remain closure obligations.

The raw BTF has **449 TYPE_TAG records**: `percpu` 190, `rcu` 107, `user` 151
and `address_space(1)` one, plus 376 DECL_TAG records. These are type records,
not tagged field/function counts. Type recovery alone does not create CPU
identity, bounds, protection or fault semantics.

## Validation and evidence

LLVM/Clang 18.1.3 and the pinned libbpf C API built the audit. The host
[regression](test_type_contract_audit.py) passes tag-order and pointer-level
preservation, scalar versus pointer-valued per-CPU slots, a tag-only control
outside the per-CPU DATASEC, unknown/unreachable controls, assembly retention,
the observed extraction-storage error, deterministic output and invalid BTF.
These checks validate the measurement; they prove no kernel execution.

```sh
.build/v-type-closures/type-contract-audit \
  /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc \
  /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  results/v-contract-repeat.json irq_fpu_usable rcu_is_cpu_rrupt_from_idle
python3 experiments/v-verifier/test_type_contract_audit.py \
  --audit .build/v-type-closures/type-contract-audit \
  --libbpf /workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a
```

Compressed raw evidence: `results/v-type-contract-audit-2d3e88d-20261007.tar.gz`.
Its 68 payloads total 137,587,176 uncompressed bytes; each was checked against
the archive. Archive SHA256:
`732a15625dcdd70d8da6a038801fd3cf02c8915a5075a3bc254cddeaccffa5e9`.
It retains commands, exact original-source measurements, superseded extraction
failures, corrected selected per-CPU IR/graphs, original user-access IR,
compiler failures, pinned helper/verifier sources, tool sources and tests.
No image is copied. The one lane build directory is reused and unused
intermediates are removed.

**End counts:** zero new accepted/running; the last KVM result remains
**12 distinct V configured-image accepted/running functions**, seven
BusyBox-traced functions and 23,360 paired cases. All six designs are written;
per-CPU, RCU and user-copy remain **0 admitted / 0 running**. This audit
attempts no stock loads, so class (a)/(b)/(c) counts are **not remeasured**;
the previous two selected record roots remain **0/1/0**. No whole-cohort
recount or all-eBPF boot is claimed.
