# v-varargs-fixed-20261010.tar.gz

Recorded from `results/v-varargs-fixed-20261010.tar.gz`; date 2026-10-10; workstream V. Storage, age and current raw availability are in the [inventory](INDEX.md).

The completed archive contains host controls, separate native/eBPF KVM fixture results and scoped before/after Linux compilation checks. [The experiment report](../../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md) and its [verdict CSV](../../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.csv) describe fixed integer arguments sharing the existing native variadic frame while pointer arguments retain their registers and call-local lifetime. LLVM 18.1.3/BPF v3 is recorded; the native canonical guest and test-run Linux 7.1.8 #108 boot separately.

The bounded generic comparison reports matching observed words and independently verified scalar exports. Typed imports and width profiles are distinct from the earlier missing-debug-types failure and separate-unit width-mismatch refusal. Scoped Linux code generation recovers `chr_dev_init`, `unix98_pty_init` and `vcs_init`; `device_create` still fails at `device_create_groups_vargs`. Final lowering comparisons check the rebuilt outputs against those tested. These are real fixture observations and host compilation recovery, not admission or execution of the extracted Linux functions, a complete WK delta, or a general variadic pointer-provenance proof. The adjacent directory record is a separate earlier snapshot; this archive contains its completed evidence.

CSV extracts: [v-varargs-fixed-20261010.tar.gz.001.csv](v-varargs-fixed-20261010.tar.gz.001.csv). The extracts retain saved diagnostics and key data; repeated log lines are not independent experiments. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
