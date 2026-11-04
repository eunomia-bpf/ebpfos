# A rebuilt queued image cannot silently become the guest

Raw: `results/wk-queued-image-rebuild-20261012/`. [CSV extract](wk-queued-image-rebuild-20261012.csv).

The [ten-import handoff](wk-native-hardware-handoff-20261012.md) queued image `2a7586863abb` and descriptor ELF `fe443d34f19f` at SC's shared native image path. A later host readback finds image `fb4facfe88af` and descriptor ELF `49ef5c22c904` at that same path, while the request still selects the committed ten-entry list. The new clock handoff is not yet pushed at this observation. WK has not adopted the obsolete request and the current full KVM wave retains image `9534c876d19e`.

The unconsumed request is retained as `.build/wk-whole-kernel/guest-refresh.image-changed.json`; no active queue remains until a pushed matching image/list handoff is prepared. `kernel_transition.refresh` now accepts the expected `image_sha256` and `btf_sha256` in a request. It compares those actual files before selecting the queued library or replacing the sole controller. A rebuilt image or descriptor leaves the request and previous library override intact. This catches the observed same-path replacement; it changes no verifier semantics, budget, program or cache recipe.

Twelve host controls pass, including matching adoption, separately rebuilt image/BTF refusal, native list/archive selection, missing inputs, completed audit, unchanged configuration and preserved workers. Exact tested sources, output and before/after artifact hashes are compressed in raw. No compiler or KVM is started by these controls and no admission/closure or BusyBox gain is claimed. Images/BTF are read in place.

The current full verification and scoped watcher continue. The clock stage can be queued once its kernel, compiler and evidence are pushed; new requests record both expected artifacts. Unused host diagnostic raw retires after this analysis and CSV are pushed; the stopped request remains as handoff context.
