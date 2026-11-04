# Literal native names containing a type-flavor separator

The compiler now emits native imports whose **full literal name** contains
libbpf's `X___Y` type-flavor spelling. Both supposedly missing lock functions
were present in the consumed image. libbpf shortened their declaration names
before lookup; registration was not missing. Adding a final compiler flavor
makes the full native symbol the name libbpf resolves. The actual prototype
and every native argument check remain intact.

The complete **11-root binding group clears 11 lookup failures and newly
admits zero functions**. All eleven pairs have byte-identical executable
sections and identical write-authority tables. The after arms reach the
verifier: six reject their map-buffer caller, two reject the native mutex
argument's scalar-only restriction, one rejects a typed-to-memory callee
argument, one rejects misaligned pointer access and one rejects scalar memory
access. [Every pair and differential record](data.csv) is retained. No root
or real lock operation is executed by this scoped check. A complete eleven-root
verbose readback retains every named body check and confirms zero new own-body
admissions, as well as matching terminal verdicts. WK acceptance is pending.

This corrects the earlier diagnosis of missing exports in
[the source-obligation report](../../../../experiments/u-imports/ownership-obligations-20261014/analysis.md).
Ten roots import `__ebpfos_native_abi___mutex_unlock_slowpath`; `pidfs_add_pid`
imports `__ebpfos_native_live___ebpfos_native_unit_54498b246558_rht_unlock`.
Their ELF and BTF symbols are present in the matching image. The first name
was shortened to `__ebpfos_native_abi`; the second to
`__ebpfos_native_live`. The compiler suffix resolves the literal names, using
ordinary libbpf relocation rather than a loader exception or bytecode rewrite.

The largest current U group remains **19 ownership failures**. A source
screen finds no missing retained argument debug records among those 19; no
argument-description rule is added for that hypothesis. A source check also
rules out fentry as a generic trusted caller: ordinary function tracing
arguments are not trusted, and this native set is registered for component
syscall programs. No tracing workaround is implemented or run. Caller,
stored-field, callback and CPU pointer lifetimes remain obligations.

## Rule and validation

Final BPF declaration emission uses the actual native name already recorded
by the compiler's checked native binding. It follows libbpf's last valid
`X___Y` separator, including its non-underscore neighbors. Leading triples
and four underscores remain literal. Unmarked user flavors retain their
meaning. Existing generated flavors are idempotent; an occupied compiler
flavor refuses. A literal name ending in an underscore cannot acquire that
flavor spelling and is refused when flavoring is necessary. Original names,
source bodies and native registrations remain intact; only the import's ELF
and BTF spelling changes. Declaration debug nodes remain uniqued, retaining
parameter types, annotations, attributes and native IDs.

Eleven host controls pass, including zero-argument declaration emission,
multiple separators, unchanged code/prototypes and collision refusal.
Existing global argument-extension controls also pass. The final 22 object
hashes equal the objects checked in KVM, after the zero-argument fix.

A **test-only pure scalar kfunc** with a literal `___` in its name exercises
the same lowering on stock Linux. Before, lookup fails and executes zero
calls. After, the actual module kfunc ID/prototype resolves, the seven-
instruction caller admits, and 2,048 complete input/result records match a
**separate native Linux KVM guest** calling the same C function directly.
This validates native name binding and call values, not the original lock
bodies, BusyBox execution or unresolved pointer lifetimes. The test module
adds no production native entry or KOperation.

## Reproduction and scope

Compressed raw is under `results/u-literal-native-imports-20261014/`: exact
commands, compiler snapshot, selected derived inputs, before/after objects,
authority tables, KVM serial/output archives and host controls. The final
compiler starts from WK's `8db0e56e21db311c5acee7800328e8d734816323` snapshot;
only the import-name header and final subprogram emission integration change.
Other shared edits are excluded. [prepare.py](prepare.py) restores only the
11 selected final type units from WK's cache and repeats final name emission;
[scope.py](scope.py) checks both arms in one scoped guest.
[fixture.py](fixture.py) builds the test module and launches separate stock
native and compiled guests. [report.py](report.py) checks the complete count,
every lookup transition, all object/authority comparisons and 2,048 results.

The group uses WK125904's actual image
`c64c4b98d385e4001d3e87985974c28e5bd28d295da153dd30df130294f8cb4b`.
The stock control/oracle image is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
`identity.json.gz` records compiler and BTF hashes. Guests have four CPUs;
the group has 4096 MiB, controls 1024 MiB. Limits are unchanged. Canonical
IR, BTF and images are referenced in place, not copied.

Initial diagnostics are retained: a distinct declaration scope failed LLVM
verification, and the scoped cache screen initially selected a source-only
unit lacking its load entry. The corrected screen selects the actual `loads`
records. The first two admitted control executions were refused because
syscall test-run does not support `ctx_out`; the final harness uses its
in-place context. None of these failed attempts receives execution credit.

Current allocator stops remain: `pcpu_next_md_free_region` rejects scalar
memory access; `pcpu_chunk_refresh_hint` rejects a native argument pointee
that must be scalar or a scalar-only structure (both currently V). Neither
newly admits here. **Manual safety annotations added: 0; production total: 1.**
