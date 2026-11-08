# Callback read dependencies through pointer merges

Recorded from `results/sc-read-alternatives-20261010.tar.gz`. LLVM 18.1.3 builds/verifies the C++ product plugin and a scoped query over canonical October 6 `2d3e88d9f` IR/BTF. Saved check revision is `dd32e881`. No image batch or KVM run occurs; this is host compiler evidence for callback read discovery.

The [read-field extract](sc-read-alternatives-20261010.tar.gz.read-fields.csv) preserves actual BTF record/member/prototype alternatives at the queried source instructions. The `fwnode_full_name_string` calls recover both compatible `fwnode_operations` read fields through merged pointers. The `ktime_get_with_offset` clocksource query retains its prior field. These are read dependencies, not new nominal pointer identity or write authority.

The [compiler controls](sc-read-alternatives-20261010.tar.gz.controls.csv) retain producer unions, mismatch/unknown/overrun refusals, unchanged discovery IR and unresolved-call metadata when representation is unavailable. A prototype-refusal false in the compatible control is expected; the mismatched control records its refusal. Initial CSV publication used CRLF and failed whitespace review; the saved final observation reports LF with unchanged parsed records. The [existing CSV lesson](../../lessons/csv-writer-git-whitespace.md) owns that toolchain fact.

Current assessment: retaining compatible read alternatives fixes loss of dependency information; unknown writers still keep the firmware calls open. The owner [analysis](../../archive/experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md) and [extract](../../archive/experiments/sc-static-calls/read-alternatives-20261010.csv) credit no newly admitted functions. This source rule needs a subsequent completed WK run for admission/closure attribution and supplies no execution or pointer-merge safety proof.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
