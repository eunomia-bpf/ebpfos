# Exact native pointer identity at the entry, 2026-10-05

A C++ entry-lowering trial on the pinned cut admits **9/73**, equal to a
fresh control. It is reverted. Routing around the ambiguous native record
name does not add an admission on this image. The retained full result is
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`, not reloaded here.
No composed execution or gain is demonstrated.

## Generic trial

The preceding [native alias trial](BTF-NATIVE-ALIASES.md) shows that the stock
global-function checker rejects duplicate native struct names even when
their C graphs agree. Twenty retained class (a) functions encounter that
boundary. Their real tracing context identifies a native parameter by its
source FUNC and argument index, rather than resolving a record by spelling.

The compiler already emits a checked native-context entry for signatures
with more than five LLVM arguments or a native by-value argument. The trial
extends that C++ lowering to a native struct-pointer argument whose record
name has multiple native definitions, including CO-RE flavors. It reads the
matching BTF through libbpf's C API. The actual native signature and its
argument word order remain the binding contract.

For these signatures, the tracing root becomes the actual component entry.
LLVM inlines the forwarding wrapper and makes its source callees genuinely
private. The emitted object has no separately callable native-ABI wrapper.
The stock checker checks those private bodies from their real caller context;
there is no falsely static description of a public export. All 26 converted
objects have only `ebpfos_program` as BTF_FUNC_GLOBAL, with retained original
bodies BTF_FUNC_STATIC. The final C++ entry validator accepts their real
native-context contract. Native parameter BTF IDs, source types and body
structure are retained. No scalar address is asserted to be a trusted pointer.

The existing L1 result service is preserved for non-void scalar results,
including all 64 bits. The trial does not discard results to make a diagnostic
load pass. Pointer results retain their existing typed result channel.
No kernel, upstream checker, verifier limit, native BTF or emitted bytecode
is edited. Python only orchestrates and reports; no removed generator is
restored or invoked.

## Same-input experiment

All 73 source units match their previously captured hashes. The control uses
the committed C++ entry emitter through `6e39f1eb` and the current matching
entry validator. Other compilation stages use the frozen `46662a6d` recipe
and plugins, with retained BTF recovery `3c6aaa1a`. The candidate differs only
in the ambiguous-name selection rule. Both arms compile all 73 functions.

The control matches 69 preceding recorded objects byte for byte. Four
pointer-return objects differ under the newer committed entry emitter:
`get_pid_task`, `get_task_pid`, `reusable_anon_vma` and `exact_match`.
The fresh control's accepted set and every rejection class nevertheless
match the preceding run. It is loaded again to avoid treating those four
changed objects as the recorded control.

| Fresh KVM arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Committed emitter control | 73 | 9 | 24 | 17 | 23 |
| Reverted context candidate | 73 | 9 | 7 | 20 | 37 |

There are no gained or lost admissions. Twenty-six objects change executable
sections because this is an actual entry ABI conversion, not a metadata-only
type-pass experiment. Four KVM guests complete 146 stock loads, with eighteen
positive admission FDs. The [73-row table](btf-native-context-20261005.tsv)
retains all before/after messages and entry modes.

Of the targeted twenty class (a) functions, thirteen now fail before the
verifier because `bpf_ebpfos_component_result` is absent from the pinned
image's BTF. `set_dumpable` instead needs the absent
`bpf_ebpfos_function_step_read`. The remaining six reach their original body:

| Function | Candidate first failure |
| --- | --- |
| `file_init_path` | only read is supported |
| `prep_compound_page` | only read is supported |
| `vm_stat_account` | only read is supported |
| `wq_worker_running` | R6 invalid memory access: scalar |
| `mnt_put_write_access` | access beyond `vfsmount`, offset 56, size eight |
| `set_tracefs_inode_owner` | access beyond `inode`, offset 528, size eight |

The scalar-field and enclosing-allocation failures remain rejected. Entry
type identity supplies neither write authority nor an enclosing allocation.
Across the entire candidate, sixteen functions need the missing scalar
result service, including three previously class (c) functions. Direct
libbpf BTF queries also confirm the original image lacks the pointer-result
and component-fault services. These are image/runtime dependencies, not a
reason to modify the stock checker or silently substitute results.

## Validation and disposition

Eleven host entry tests pass. The new test-only C++ fixture adds same-name
native records, both equal and conflicting, while preserving the original
FUNC and argument type IDs. The real compiler emits a checked context entry
in both cases, and keeps a unique-name signature as a native export.
Host execution checks the original pointer and scalar values through
`UINT64_MAX`; actual BPF emission and entry validation are also checked.
Initial fixture runs omitted unrelated-function DCE before BPF codegen and
the existing globals plugin for a map regression. Those setup failures and
the corrected complete test run remain in raw evidence.

Read-only form audits find zero indirect callx forms, reserved R11 operands
or invalid terminal forms: **218 functions** in the 73-object control and
**192 functions** in the 73-object candidate. The difference is the 26
forwarding wrappers removed by ordinary LLVM inlining. Original source
bodies remain checked. The previous 30 invalid-form repairs stay at LLVM
IR origins; this trial adds no form repair.

With no admission gain, the candidate C++ rule, new regression and fixture
helper are reverted; their snapshots remain in the archive. The live entry
emitter and tests match their control snapshots. No full 1,031-root rebuild
or load is repeated for this unsuccessful focused trial.

## Raw evidence and identities

Raw: `results/v-btf-context-20261005.tar.xz`. It contains both newly built
object arms, both emitter snapshots, the candidate test fixture, frozen
compiler plugins/orchestration, source hashes, type/linkage and form audits,
entry validation logs, the comparison table, and four new guest wire logs.
Unchanged captured source units reuse
`results/v-btf-parameter-20261005.tar.xz`; preceding recorded objects reuse
`results/v-btf-linkage-20261005.tar.xz`. Expanded intermediates and redundant
old objects are deleted. Archive integrity and artifact hashes are checked
before deleting the expanded evidence directory.

LLVM 18.1.3; stock Linux 7.1.8 from
`/workspaces/canonical/20261004-f696333e3/`; original 1,031-root cohort.
Image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Linked IR SHA-256:
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
Static loader libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Loads are ordinary FENTRY diagnostics, flags zero, no attach and no L1 flag.
Host differential checks are diagnostics; no native-context composed KVM
execution is claimed on an image missing its required runtime services.

**End counts: fresh control 73 compiled / 9 accepted, classes 24/17/23.
Fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c) 7/20/37.
Retained full cut 784 compiled / 9 accepted, classes 24/17/734, including
711 libbpf BTF-resolution failures in (c); not reloaded here.
V composed gain 0.**
