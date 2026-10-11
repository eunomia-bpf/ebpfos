# Timekeeping output effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode operand-independent assembly through MC and retain every indirect operand's complete backend load/output-spill footprint | Pending WK; eight false writers removed in seven actual timekeeping bodies, including four sites in three CORE bodies | Seven bodies LLVM-verified with identical printed IR; 11 static/53 indirect compiler groups pass; no KVM |

The affected CORE functions reach 14,352, 14,352 and 14,347 overlapping image
roots in M2's saved `132432` graph. WK `081925` still has **2,957 own-body /
2,735 closure-complete**; APIC read/write and clock remain open. Other unknown
writes/updates prevent an immediate closed-set claim. WK's completed mixed-input
delta names four losses, all U's unregistered `locked_or8`, and none owned by SC.

[Counts and checks](clock-constraint-effects-20261011.csv). Raw
`results/sc-clock-constraint-effects-20261011/`, compressed after publication
as `results/sc-clock-constraint-effects-20261011.tar.gz`, retains the frozen
compiler, seven-body extract from WK's `111520` prepared input, paired queries,
commands, hashes and compiler controls. Canonical BTF and the descriptor image
are referenced in place. No whole-image batch or closure fixture was run.

The first candidate changed zero sites: LLVM parses `=*rm` into separate
`r` and `m` codes. The retained inspector and corrected comparison account for
both choices, including possible output spills. Callback storage, missing
widths, referenced operands, implicit memory and overruns remain protected.
