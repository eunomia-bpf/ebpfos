# Fourteen-entry original IRQ-flags guest handoff

Raw: `results/wk-native-irq-handoff-20261012/`. [CSV extract](wk-native-irq-handoff-20261012.csv).

The sole active wave `wk-20261012T212637Z` continues its eleven-import load preparation on image `fb4facfe88af`. Its actual image/descriptor hashes still match its recorded identity. No new whole controller, compiler or KVM guest was started for this handoff.

The queued guest is now P's verified fourteen-entry image at `.build/p-native-irq-image-20261012/image`: bzImage SHA256 `4066bb1a67feb29104eceb236f87af4399144c9ed5c9f0b1d1dea339673832d3`; descriptor vmlinux ELF SHA256 `acae195d187fd9a4b4546798754ed3b9302f3bbdaa2c36e7bfae89fce1f9ee6e`. The guest BTF bytes recorded by P have a different identity, `33e1402c73e7`, and are not confused with the descriptor ELF.

This is P's incremental native link: base kernel pin `4de928bd548e37a3f39e7240e53c028b940b8f86`, registration pin `6c3903a85613ff0ad3c057ce9dc32f10688b5176`, inherited base version object. It adds only the original `native_save_fl` registration to the prior thirteen contracts, without a new body, prototype rewrite or KOperation. [P's executed boundary differential and CSVs](../../../experiments/p-asm-files/native-irq-differential-20261012.md) record 4,096 paired snapshots/IF-derived outputs with zero mismatches across four CPU affinities, using separate four-CPU/1-GB guests. These are P's boundary observations, not WK whole-image admissions.

Independent host readback matches P's two artifact hashes, all prior thirteen list contracts, the list at the committed registration pin, the exact original CR4 inline template and matching L1 libbpf. Configuration delta is the empty mapping; SHA256 is `758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`. The first diagnostic incorrectly compared that mapping with an empty list and stopped before changing the queued marker; the corrected empty-delta check passes.

Only the small list is frozen into `.build/wk-whole-kernel/native-set-6c3903a85.def`. Canonical IR/BTF/images stay in place. The new image's configuration, original inline template and library refer to the retained thirteen-entry build, which remains required. The prior queued thirteen-entry request is retained in the compressed handoff record and is superseded by this fourteen-entry request. The existing expected-artifact comparison protects adoption from an observed same-path image rebuild.

The controller adopts the queued image only after the current full named-verdict audit. WK preserves four CPUs/4096 MiB, four compilation workers, six preparation workers, batch size 128 and unchanged verifier limits. Prepared source and actual object/verdict keys are recomputed for the changed descriptor context; old numeric bindings are not replayed. Native-aware whole-image admission, closure and BusyBox deltas remain pending. The declared list still has 170 entries, including the newly declared but unregistered `ktime_get_ts64`.

Unused handoff raw retires only after this analysis and CSV are pushed and read back; queued image/template/library/list inputs remain.
