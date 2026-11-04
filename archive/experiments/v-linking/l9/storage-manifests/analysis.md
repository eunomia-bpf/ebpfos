# Native table storage through Source publication

Question: can automatic table discovery and the existing publishers preserve
same-named Native objects as separate binding points?

Setup: Linux 7.1.8 uses the prepared LINK kernel from the storage-identity PoC,
with per-view data mappings enabled and Native text shared. The matched module,
real ext4 image and diagnostic Source callback are reused under
`/workspaces/link-inputs/storage-manifests`. Clang/LLVM 18 builds the Source and
publishers; libbpf loads through the upstream verifier and JIT. The KVM guest
uses `host,pcid=off,la57=off`, `pti=off mitigations=off`. Raw execution is under
`results/autobind-l9/storage-manifest-passed-kvm/`; the config records the exact
recipe. No new kernel build was needed.

The shared Source declaration resolver now exposes the original ELF section
and offset as well as its symbol name. Its existing allocation index retains
separate same-named objects at different addresses. This supplies a storage
location, not typed memory permission. Existing typed-symbol and extent
checks are unchanged. Missing coordinates leave the ordinary symbol hint;
they do not stop compilation.

The component reader carries these coordinates and the distinct Source marker
through table bindings. The existing packager uses the marker for its BPF map,
while retaining the Native name for publication. Image preparation preserves
these fields. The existing image loader groups storage by name, section and
offset, and finds each object's marker independently. Component versions use
the same BTF resolver and table preparation through the extended table API.
Both paths resolve the actual live VAR ID rather than saving an ordinal from
a different BTF image. Unqualified legacy names still work when unique;
ambiguous names cannot silently choose another object.

| Focused control | Result | Evidence |
|---|---|---|
| Separate Source files with the same Native static table name, including DWARF 4 | Distinct coordinates and markers survive discovery and component packaging | `results/autobind-l9/storage-manifest-unit-passed.log` |
| Live BTF lookup, inherited records, missing locations and legacy ambiguity | Pass | Same unit log |
| Existing untyped Source storage recovery | Pass | Same unit log |
| Component publication of each real probe-profile table | Correct table selected; Native peer and rollback pass | `storage_identity` guest output |
| Image publication of the same-named tables together | Verified eBPF callbacks selected; peer remains Native; rollback restores both | Same guest, including `profile-image.json` and `profile-image-checks.csv` |
| Inherited Core and module table composition | Pass with the rebuilt publishers | `inherited_table_views` guest output |

The execution test reads the real kernel-probe and user-probe profile files.
The user-probe executable resides on real ext4. Both Native tables are named
`profile_seq_op`; their Source diagnostic callback returns a permission error
without using Native pointer arguments. The program loads as verified using
the existing field-prototype context. This demonstrates publication and
selection, not compilation or verification of Linux's profiler implementation.
The test derives its manifest locations from live BTF; the separate compiler
control demonstrates declaration-to-ELF discovery automatically.

Initial host logs are retained. An exact-metadata assertion needed updating,
and the new packaging fixture initially bypassed Source extraction and its
ABI-root preparation. It now uses the existing component compiler. Another focused run encountered a concurrent
`native_import_names.h` build error; its owner repaired the header, and the
focused tests were rerun. That foreign edit is excluded from this change.

Limits: a binding needs usable Native section coordinates or a unique legacy
name. Qualified locations that remain ambiguous across provider records are
rejected rather than guessed. General mutable holders, preinitialized deferred
operation inheritance, eventual graph reclamation, the existing paging
restrictions and full Linux Source ext4/socket/scheduler/workqueue acceptance
remain open. No full suite, census, coverage or performance run was performed.
No NOP, reserved entry, Native text mapping, owner adoption, call-path check or
extra call-path instruction is added.

Conclusion: same-named storage now remains distinct through automatic discovery,
component packaging and both existing publication paths. The focused KVM tests
select the actual Native tables and restore them. L9 remains in progress;
L5 follows it.
