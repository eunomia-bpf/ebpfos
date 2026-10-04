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
