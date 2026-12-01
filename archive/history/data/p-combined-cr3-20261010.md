# p-combined-cr3-20261010

Recorded from `results/p-combined-cr3-20261010`; date 2026-10-10; workstream P. Storage, age and current raw availability are in the [inventory](INDEX.md).

This host candidate attempts to recognize a combined read/write of CR3 and bind it to the existing reload operation. The saved compiler base is `9eaf4e933a74851b2b84987f14c49ab05fb295ea`. The original Linux-derived input lifts and generates a BPF object, but the negative control fails: a source stream containing exception-table directives is unexpectedly bound as a reload. The emitted instruction list alone has lost source section/data semantics. The failure remains a real limitation of this candidate; positive code generation does not validate it. There is no KVM admission or execution result here, and no whole-kernel gain. The saved patch is a candidate snapshot, not evidence that today's compiler still uses it.

CSV extracts: [p-combined-cr3-20261010.001.csv](p-combined-cr3-20261010.001.csv). The extracts retain saved diagnostics and key data; repeated log lines are not independent experiments. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
