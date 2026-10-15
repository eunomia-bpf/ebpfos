# Checked NULL uses — scoped progress, acceptance pending

| Generic rule / group | Size / checked | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Explicit checks before nullable memory, arithmetic and required arguments; existing terminal trap | 67 / 41 | 33 | 3 | 0 | Blocked: terminal-effect test-run returns EPERM; zero compiled invocations |
| Existing comparison / walk controls | 7 / 7 | — | 0 | 0 | One baseline admission retained; both walks still rejected |

[Function data](CHECKED-NULL-USES-20261015.csv), [counts](CHECKED-NULL-USES-20261015-summary.csv).
The three scoped gains are `task_dead_fair`, `generic_fillattr`, `i8042_command`.
Eight representative original programs preceded class application. Final96 paired
KVM loads use LLVM18.1.3, the captured25490598d programs plus this rule, image
c74a822dde65,4 CPUs/4096 MiB and the unchanged WK003254Z authority/limits.
All48 baseline ELFs and verdicts exactly match WK. Every recovered program
passes LLVM verification and adds zero checks on a second pass. The pipeline
runs this C++ mechanism inside `types`, so saved standalone units retain it.

The26 unchecked inputs were retired by WK; recovery would require repeating
its unavailable image preparation. No replacement baseline or whole-image run
was invented. Eight checked bodies still stop in the NULL class. Known-NULL
native call arguments retain the real checker refusal: an earlier candidate
incorrectly made four additional bodies always trap; those gains are withdrawn.
The existing UD2 operation preserves both Linux invalid-opcode dependencies.
No new operation, kernel rule, type/lifetime promise or budget is added.

Raw: `results/v-null-use-poc-20261015/` (`summary.json.gz`, paired records,
`class-restoration.json.gz`, `class-missing.json.gz`, frozen checks archive).
The representative attempt reuses the admitted `generic_fillattr` object and
an actual mapped-file inode. A separate native boot completes128 metadata
cases. The compiled object loads, but L1 prohibits BPF_PROG_TEST_RUN when
`kop_terminal_effect` is set; no compiled execution/differential is credited.
Initial annotation/build, sysfs and stock bpf_throw/unwinder failures remain raw.

WK acceptance and a permitted component-entry differential remain pending.
Next scope is the129-function8250 module cut; use WK's fresh class table and
its real outside native boundary, with entry regressions first. Historical
seven scalar/one nullable stops are not fresh module-cut verdicts.
