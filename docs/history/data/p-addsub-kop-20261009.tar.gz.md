# Scalar locked add/subtract — 2026-10-09

Saved host run: `results/p-addsub-kop-20261009.tar.gz`. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Bind LOCK ADD/SUB32/64 fetch-add descriptors when source alignment is unknown; reconstruct SF/ZF from the old word, preserving operands/clobbers | WK admission unmeasured. Saved matched replay removes 75 ADD/SUB sites; 25 functions leave assembly, six core; none re-enter. | Initial and final 58-control host suites pass. [Separate saved KVM comparison](p-addsub-kop-kvm-20261009.tar.gz.md): 1,024 native/eBPF pairs, zero differences; canonical stock admission; misaligned words reject. |

[CSV pages](INDEX.md) preserve baseline/candidate and initial-probe deltas, every named function leaving assembly, opcode forms, commands and actual diagnostics. Historical core functions leaving assembly are `file_free`, `folio_remove_rmap_ptes`, `folios_put_refs`, `gup_put_folio`, `pmd_install` and `queued_read_lock_slowpath`. These are saved assembly reductions, not newly admitted functions or an attributable WK gain.

The baseline codegen control fails because `lock;` remains in the output; its assertion and original IR remain in CSV. Register and signed-immediate forms retain their own observations. Host success and the bounded guest comparison do not prove arbitrary alignment, concurrent atomicity, interrupt behavior, whole-kernel closure or BusyBox boot. Saved identities and missing invocation/outcome evidence retain their original scope.

All indexed extract pages are unchanged. Prior reader corrections remain in Git history. Repeated log observations retain counts and first/last source coordinates rather than repetition ordering. No canonical IR/BTF/images or objects were copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `14bd644b`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
