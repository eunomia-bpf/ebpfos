# Final load receipts and log-retry diagnostics

Raw readback: `results/wk-busybox-open-scope-20261014T163005Z/archive-member-readback.json.gz`; source archives under the same run's `kvm/`. [Key CSV](wk-scoped-log-retry-members-20261014.csv).

An initial independent archive check treated every `.json` member as a function load. Two of the observed archives had extra files such as `11017.log-8388608.json` and `12108.level1-log-16777216.json`; these retain log-buffer/level retry diagnostics, rather than additional selected functions. That check incorrectly called their missing final-triplet companions incomplete loads. The corrected join selects numeric final receipt IDs and checks them against the existing planned object map.

The 6 observed archives contain **768 distinct final load receipts** and **12 diagnostic JSON members**. Every final receipt has nonempty valid JSON plus its verifier and libbpf members; final IDs are disjoint and belong to the 776 planned objects. The production loader reader already looks up the explicitly planned IDs, so no runner or verdict changed. This extraction adds zero compiler or KVM calls. It supplies archive-role evidence, not an admission or closure result; the complete scoped audit and result remain separate.
