# Preserve object arguments across checked indirect calls

The existing source/native object-argument walk discarded an incoming record when it was forwarded to an indirect call. The call target and its argument contract are independently checked by the ordinary verifier. Discarding the incoming record first instead selected byte memory, scalarizing its pointer fields before that call was reached.

The walk now permits an actual argument of an indirect call to retain the same layout-checked incoming object description. An incoming object used as the call target is still refused by this proof, and inline assembly is still excluded. Complete source/native layout checks and every existing access, nullability, trust, reference, address-space and typed-store obligation remain. No target set, pointer trust, non-NULL field, lifetime, extra span, Native promotion or runtime instruction is introduced.

## Matched production replay

Both arms use committed main `798bbb016e6bc93eafa284698c48fbfe5cb062e5`, the same Native49 image at kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, fresh matched extraction, and all 68 selected roots: 49 entry/forwarded-parameter origins and 19 typed-field origins. The candidate changes only this type-pass rule. Changed current-main compiler consumers and the custom BPF frontend were rebuilt; the separate `census-unit` packaging consumer was also rebuilt. Both arms were repackaged and loaded again after that correction. Only the final receipts are counted. Commands and inputs are in `config.json`; every tier and next barrier is in `results.csv`.

| Group and actual first barrier | Before | After |
| --- | ---: | ---: |
| Typed field: scalar type loss | 5 | 4 |
| Typed field: all pointer provenance | 13 | 13 |
| Typed field: Native sequence | 5 | 5 |
| Typed field: Native call contract | 1 | 1 |
| Typed field: verified | 0 | 0 |
| Parameter: pointer provenance | 6 | 6 |
| Parameter: Native call contract | 29 | 29 |
| Parameter: Native sequence | 13 | 13 |
| Parameter: BTF metadata | 1 | 1 |
| Parameter: verified | 0 | 0 |

`vfs_mkobj` now retains its `dentry` record at entry: its next error changes from `R1 invalid mem access 'scalar'` to `R1 invalid mem access 'untrusted_ptr_or_null_'` when walking the parent pointer. This removes one type-erasure site, not the complete pointer-provenance barrier. Its field still needs a valid trust/nullability/lifetime proof. The other 67 actual verdicts are unchanged, and all 68 remain trusted.

This repair clears no additional parameter-origin barrier. The preceding source-contract repair cleared one measured entry barrier, `regs_bounds_sanity_check_branches` (7 to 6), whose next failure remains the complete Native memory contract for `reg_bounds_sanity_check`. On this fresh replay, 43 parameter roots hit an earlier Native or BTF barrier; their historical A3 pointer sites are not claimed cleared. The six currently exposed parameter roots are `bpf_prog_array_delete_safe`, `widen_imprecise_scalars`, `btf_kfunc_kop_set_contains`, `fill_mg_cmtime`, `acpi_pci_link_check_possible`, `static_call_site_cmp`.

The most recent 250-sample E9 is still `20261104T153128Z`, with 3/250 verified. It predates this repair and was not refreshed within its six-hour interval. The stopped VERIFY records were preserved unchanged in `abb931c39e`; no barrier-removal experiment or diagnostic switch was run.

## Focused checks and limits

The existing read-only argument test passes eight host layout controls and seven instruction-preservation comparisons. New controls retain an object forwarded as an indirect-call argument and refuse treating that same incoming record as a callable pointer. Those two controls check compiler metadata; they do not claim indirect-call execution. The existing four positive KVM executions and eleven invalid-caller rejections also pass on the current SDK and matched image, in 40.09 seconds with one marker warning. Production load receipts demonstrate the changed field type and its still-enforced next barrier; they do not demonstrate complete function admission.

Shared available memory was checked before the jobs (21 GiB at the current compiler rebuild); guests used the existing 2048 MiB replay setting, sequentially. Completed own scratch was deleted and byte-identical outputs were hard-linked while retaining every named input path. Reclaimed **246,759,424 allocated bytes**: 46,358,528 from scratch and 200,400,896 from duplicate outputs. No peer scratch was removed.

Next is the remaining typed-field representation and trust/nullability work. A mandatory incoming source access alone does not prove a loaded field live, trusted or non-NULL.
