# Binding module storage without a unique symbol anchor

Question: can automatically discovered callback storage bind when its loaded
section contains only same-named local variables?

Setup: the prepared Linux 7.1.8 LINK kernel uses automatic per-view data
mappings. The kernel changes extend the existing operations-map storage
resolver and Linux's existing module section metadata. Clang/LLVM 18 compiles
the module and Source callbacks. The existing patched upstream pahole v1.31,
normal BTF normalization, libbpf, verifier and JIT remain the producer/load path.
Inputs are under `/workspaces/link-inputs/section-storage`; the single reused
build is `/workspaces/link-inputs/build`. The guest uses
`host,pcid=off,la57=off`, `pti=off mitigations=off`. The config records commands.
The prepared kernel archive contains the compatible prior LINK implementation
plus this change; it does not include every unrelated current kernel edit.

The fixture's separate source units retain local variables named `methods` in
one read-only loaded section. The section has no uniquely named variable to
serve as an address anchor. Its callbacks lack patchable entries. The shared
reader discovers each original section offset from its C declaration and ELF
storage. The existing Source component compiler extracts the changed callback
into its holders, packages their distinct markers and prepares the image.
The selected Source body is a diagnostic scalar callback, not a claim of
Linux-source profiler or workqueue admission.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous kernel with corrected module BTF | Source callback verifies; map creation fails with `ENOENT` because every anchor name is ambiguous | `results/autobind-l9/section-storage-before-kvm` |
| Loaded section lookup, bounds and legacy anchor fallback | Pass with the real resolver and section lookup under host reference mocks | `results/autobind-l9/section-storage-passed-unit.log` |
| Relocatable ELF data after debug sections | Correct BTF section and offset; allocated bytes unchanged | Same unit log |
| Each same-named module table selects its own storage | Pass; verified eBPF callback, Native peer and rollback | `results/autobind-l9/section-storage-final-kvm/section_storage` |
| Simultaneous cgroup rules and independent removal | Pass; removing one rule leaves the peer's choice active | Same guest and `section-storage-entry-kvm` |
| Automatic Source image publishes the holders together | Pass; verified copies, rollback and module unload | Same guests, including `section-image.json` |
| Callback has no patchable Native entry | Pass | `results/autobind-l9/section-storage-entry-kvm` |
| Core storage identity and inherited provider composition | Pass, including real profiler reads over ext4 and existing work/timer controls | `results/autobind-l9/section-storage-final-kvm` |

The kernel resolver now first uses the module's already retained, relocated
ELF section address. BTF supplies the variable's section-relative offset and
extent. Existing owning-provider references, module leases, Native storage
bounds, callable contracts and read-only mapping checks still apply. The
section lookup uses no interface-name list and creates no new metadata store.
Where section attributes are unavailable, the existing unique-symbol anchor
path remains. Core lookup is unchanged.

The experiment also exposed a producer defect. In relocatable objects,
unallocated debug sections can overlap the temporary address ranges used for
loaded sections. Pahole's existing section search could select debug storage
before reaching a later real data section. The retained static-storage patch
now selects only included loaded sections. Existing ELF extent/alias checks
and the normal BTF storage normalizer still decide which declarations describe
real storage. The focused encoder control checks the emitted location and
unchanged allocated contents; no separate parser or producer was added.

Initial logs remain. `section-storage-baseline-kvm` caught the producer defect
before any table was discovered. After fixing the encoder, `before-kvm`
reproduced the actual kernel lookup failure. An initial fixture build expanded
Linux's `noinline` macro inside an attribute; the fixture now uses the ordinary
protected attribute spelling. A host run omitted the reader environment
variable; the corrected focused run passes. A failed patch-reversal attempt
wrote only scratch files; the retained patch was then applied and compared
successfully. These setup failures are not Native fallback results.

Limits: loaded-section lookup currently reuses metadata available with module
sysfs and kallsyms; configurations without it retain the old anchor fallback.
Mutable fields and preinitialized deferred-operation inheritance remain open,
as do complete Linux Source ext4/socket/scheduler/workqueue acceptance,
eventual graph reclamation and existing paging restrictions. No full suite,
census, coverage or performance run was performed. This adds no NOP, reserved
entry, Native text mapping, owner handoff, runtime capture, wrapper or ordinary
call-path instruction. New work occurs only during metadata production and
cold preparation.

Conclusion: same-named module storage no longer needs a uniquely named symbol
in its section. Automatic Source holder discovery, verified callback selection,
independent rules, combined image publication and rollback pass KVM. L9
remains in progress before L5.
