# Type provenance on the pinned per-function cut (2026-10-04)

The selected matching-image cohort has **1,031 functions, 867 compiled BPF
objects, and 167 stock-verifier admissions** in
`results/u-closure-20261004/selected-round5/coverage.tsv`. The pinned Linux
image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
the linked Clang/LLVM 18.1.3 IR SHA-256 is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The running kernel is Linux 7.1.8. These are admissions, not composed
BusyBox executions.

## Per-function split

The [TSV](type-proof-split.tsv) records every one of the **700 compiled but
unadmitted** rows, its first recorded failure, the raw first diagnostic, and
the typed-entry diagnostic where tested. The
[script](type_proof_split.py) regenerates it from
`results/v-type-proof-20261004/rejected-raw.tsv` and
`results/v-type-proof-20261004/fentry-ten/type-audit.tsv`.

| First-failure triage | Functions | Meaning |
| --- | ---: | --- |
| (a) Type provenance candidate | 72 | A scalar or unknown pointer reaches a memory access or a per-CPU pointer argument; source-level type may have been lost. |
| (b) Full type alone cannot clear the observed rejection | 53 | The diagnostic is a read-only write, range/loop/offset or pointer-operation restriction, or another typed verifier constraint. This is an observed first barrier, not a proof that no generic lowering could ever work. |
| Outside the proposed two-way type split | 575 | Import authority, BTF/ELF load, unsupported BPF form, or an interleaved diagnostic. These cannot honestly be called either lost type or intrinsically unprovable C. |

The 575 outside rows comprise 280 denied native imports or unregistered
KOperations, 178 libbpf open failures, 51 other program/ABI failures, 38
unresolved extern BTF names, 14 unknown opcodes, 13 libbpf load failures,
and one interleaved diagnostic. In particular, BTF FUNC visibility does
not authorize a native kfunc call. Seven compiled rows have an empty
`syscall` section; a load status without a loaded program is not verifier
admission. The stock-verifier split of *source C* into exactly (a) and (b)
cannot be certified from these artifacts: many functions never reach a
typed memory proof, and a function can have both a type loss and a later
independent verifier barrier.

## Generic typed-entry experiment

I exercised the existing generic `--entry-mode fentry` lowering on all
**125** rows whose baseline first failure was either `verifier_invalid_access`
(69) or a `verifier_pointer_type` rejection other than a denied native import
(56). It takes function parameters from the matching kernel BTF rather than
presenting an arbitrary synthetic byte-map pointer. This retains verifier
semantics and supplies real kernel pointer provenance; it does not assert a
type for a scalar loaded from a BPF map.

The four-vCPU KVM run compiled **124/125**, and the stock verifier admitted
**0/124**. Its raw coverage, objects and guest logs are under
`results/v-type-proof-20261004/fentry-ten/`. Guest logs explicitly identify
BTF argument types in 86 of the 124 loaded objects. Of the 72 (a)
candidates, 71 compiled in this run; their next visible barriers include
23 read-only accesses, 22 import/KOperation authority failures and ten
still-scalar pointers. The run therefore changes the selected cohort by
**0 compiled / 0 admitted**: it supplies no verified replacement object.
The selected totals remain **867 compiled / 167 admitted**. Composed
execution was not rerun, so no composed-count gain is claimed.

The failures identify why a type-only cast would be unsound. For example,
`find_filesystem()` loads the typed source global `file_systems` from a BPF
data map; the verifier then sees the loaded value as `scalar` and rejects
the dereference. The pinned BTF does not expose the static variable as a
usable VAR import. Retyping that scalar would claim kernel pointer
provenance that the stock verifier cannot establish. Conversely,
`arch_uprobe_clear_state()` has a `mm_struct` BTF argument in the typed
run, yet the verifier correctly rejects a write through
`rdonly_untrusted_mem`. `insert_vmap_area()` reaches a `ptr_rb_node`
container offset of `-16`, which the stock verifier rejects despite the
typed pointer. These require a real verifier-provable source or a different
component boundary, not an integer-to-pointer cast or a hidden runtime
substitute value.

No compiler rule was committed from this trial because none increased
stock-verifier admission. No runtime-checked fallback was used. Arena
compat isolation is not type verification. The raw guest result for
`anon_vma_clone` also demonstrates one console-interleaving false negative
in the selected table: its isolated KVM log at
`results/v-type-proof-20261004/anon-vma-isolated/guest.log` records
`PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`; the published cohort
count above is left at its recorded 167 pending a clean whole-cohort
selection.

## BTF VAR provenance check

I compared all 100 data-symbol references in the 124 typed-entry BPF
objects with VAR records in the exact guest `vmlinux` BTF. They have 79
distinct names, but only two have matching VAR entries:
`__percpu_rwsem_rc_dup_mmap_sem` and `rcu_tasks__percpu`. The 77 others,
including `file_systems`, `dup_mmap_sem`, `rcu_state`, and `emptied_ns`,
have no VAR entry that a typed extern import can bind. The raw inventory
is `results/v-type-proof-20261004/btf-var-pilot/{data-uses,data-btf}.tsv`.

For the two `uprobe_*_dup_mmap` roots, I tested an experimental native-data
import of the BTF-visible per-CPU VAR, using the pinned cut splitter and
the same fentry ABI. Libbpf resolved the VAR to guest BTF id 24985, and
both objects compiled and ran through the four-vCPU KVM load test. Both
were rejected at the original `type=scalar expected=percpu_ptr_` access:
the actual pointer came from `dup_mmap_sem.read_count`, whose containing
global is still copied into BPF map data. The source initializer points
that field at the imported VAR, but the containing global is mutable and
has no BTF VAR record. Replacing every later field load with its initial
value would require proof that the field never changes; the initializer
alone is insufficient. Raw plugin, objects, coverage and guest log are in
`results/v-type-proof-20261004/btf-var-pilot/`. This diagnostic import
is not a committed compiler rule. The selected cohort remains **867
compiled / 167 admitted**, with **72 (a) candidates / 53 (b) observed
first barriers** and 575 outside the two type classes. Composed execution
was not rerun.

## Remaining scalar origins after typed entry

The [13-row source-pattern table](typed-scalar-origins.tsv) identifies every
typed-entry first failure that still reported a scalar pointer or a scalar
where a per-CPU pointer was required. Eight load a kernel pointer through
a BPF data-map copy of a global, four receive a pointer-to-pointer or
`int *` output argument that the fentry verifier supplies as a scalar, and
one reads `task_struct.worker_private`, a `void *` field whose following
`struct worker *` cast carries no verifier trust. These are provenance
origins, not missing C spelling. `pcpu_next_md_free_region()` is a direct
example: BTF identifies its `pcpu_chunk *` first argument, but the second
`int *bit_off` argument is scalar at the stock verifier entry and its first
load is rejected.

The stock verifier's kernel-BTF access rule in
`kernel/kernel/bpf/verifier.c` also reports `only read is supported` for
ordinary writes through `PTR_TO_BTF_ID` unless the program type supplies
a dedicated `btf_struct_access` operation or the object was allocated by
the BPF program. This explains why recovering the fentry `mm_struct` type
in `arch_uprobe_clear_state()` exposes a read-only write rejection. A
compiler cast cannot make the native object writable under that rule.
Among the 72 first-failure (a) candidates, the typed-entry trial found
**zero confirmed type-only admissions**: 71 compiled and all 71 hit a
further stock-verifier or loader barrier. This does not prove no future
generic compilation rule can admit one, but it rules out treating BTF
metadata alone as the missing rule for this measured cluster. The cohort
remains **867 compiled / 167 admitted**, with **72 (a) first-failure
candidates / 53 (b) observed first barriers**, plus 575 other failures.

## Typed entry with the existing native-import source fallback

The first typed-entry test left denied native imports as a later barrier.
I reran the same 125 memory/type roots in four-vCPU KVM with the existing
generic `--denied-native-imports` source fallback and its matching-image
preflight-safe filter (`denied-third-union.txt`). All roots used the same
pinned image, cut splitter, BTF entry, and compiler revisions as the prior
typed-entry trial. Raw coverage, emitted objects and guest logs are in
`results/v-type-proof-20261004/fentry-denied/run/`.

This variant compiled **77/125** and the stock verifier admitted **0/77**.
Within the 72 first-failure (a) candidates, **45** compiled and **0** were
admitted. Expanding imported source exposed 34 unmapped inline-assembly
first failures and eight LLVM errors; among the compiled objects the first
failures were 35 general verifier rejects, 25 pointer-type rejects, 12
invalid accesses, four unresolved extern BTF names, and one libbpf load
failure. The per-root selector therefore has no verified object to add.
The measured 1,031-function result remains **867 compiled / 167 admitted**,
with **72 (a) first-failure candidates / 53 (b) observed first barriers**
and 575 other failures. No composed execution was claimed. This paired
trial confirms that the prior zero admission was not solely caused by the
denied-import barrier; it does not justify retyping map-loaded scalars.
