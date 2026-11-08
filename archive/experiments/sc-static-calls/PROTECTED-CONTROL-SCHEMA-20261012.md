# Protected CALL control repair

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Supply the synthetic key’s BTF schema in the existing generic control | 0 measured | Frozen standard indirect-call image: landed test aborts at missing binding; repaired test passes, compiler rules unchanged |
| Protected CALL write-coverage candidate, withdrawn | 0 measured | Missing/malformed bodies and module assembly remain obligations; real callee store retained |

LLVM/Clang 18.1.3; source `4f5f69e4b`, kernel headers `e538a77cc`.
The first test edit used the wrong LLVM JSON accessor; its failed build is
retained. The later failure exposed dependence on a different fixture’s BTF.
The test now creates its own key VAR/schema and checks binding presence.
No new fixture, canonical asset copy, whole-image batch or KVM run.

The candidate cannot restore the four delay regressions: WK discovers bindings
before unit extraction removes module assembly. Saved WK `082200` already
lifts the INT3 selftest’s MOV32 writer but refuses its INT3 caller. P must
record the resumed argument’s transport through the saved exception frame;
SC can then consume that relation while retaining unknown entries/writers.
APIC read/write and clock read remain open; [current ranks](PRIORITY.md).

[Key CSV](protected-control-schema-20261012.csv). Raw commands, failed attempts,
frozen sources and withdrawn patch: `results/sc-protected-coverage-20261012T094459Z/`,
retained as `results/sc-protected-coverage-20261012T094459Z.tar.gz`.
