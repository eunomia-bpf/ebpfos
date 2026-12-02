# Final-image LTP and kselftest, 2026-12-02

| Suite | Job | Execution commit | Items | Native pass | Native fail | Native skip | AOT pass | AOT fail | AOT skip | Same | Different | Unpaired |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kselftest | 3428 | 2c43bb60605d69288264cb75cb0a4c8a0ff1024c | 125 | 69 | 50 | 6 | 68 | 51 | 6 | 124 | 1 | 0 |
| LTP | 3427 | 7705edbe7da311bf3a828f4d68f80a0ab72ccb11 | 214 | 199 | 8 | 7 | 199 | 8 | 7 | 214 | 0 | 0 |

| Suite | Item | Job | Native status | Native rc | AOT status | AOT rc | Native verdict lines | AOT verdict lines |
| --- | --- | ---: | --- | ---: | --- | ---: | ---: | ---: |
| kselftest | x86__mov_ss_trap_64 | 3428 | pass | 0 | fail | 143 | 0 | 0 |

| Suite | rc | Native items | AOT items |
| --- | ---: | ---: | ---: |
| kselftest | 0 | 69 | 68 |
| kselftest | 1 | 37 | 37 |
| kselftest | 4 | 6 | 6 |
| kselftest | 134 | 1 | 1 |
| kselftest | 139 | 3 | 3 |
| kselftest | 143 | 9 | 10 |
| LTP | 0 | 199 | 199 |
| LTP | 1 | 1 | 1 |
| LTP | 2 | 6 | 6 |
| LTP | 32 | 7 | 7 |
| LTP | 139 | 1 | 1 |

| Suite | pass rc | skip rc | fail rc |
| --- | --- | --- | --- |
| kselftest | 0 | 4 | 1, 134, 139, 143 |
| LTP | 0 | 32 | 1, 2, 139 |

| Parameter | LTP | kselftest |
| --- | --- | --- |
| Kernel gitlink | c6426300d83284b1a41d6fc039ca20944912e017 | c6426300d83284b1a41d6fc039ca20944912e017 |
| Rung | 04-isolation | 04-isolation |
| Queue class | kvm | kvm |
| Trial | 1796220441256933439 | 1796220442334055795 |
| Native executions | 1 | 1 |
| AOT executions | 1 | 1 |
| QEMU RAM MiB | 2048 | 2048 |
| QEMU vCPUs | 4 | 4 |
| Per-item timeout seconds | 60 | 40 |
| Queue return code | 0 | 0 |
| Runner return code | 0 | 0 |
| Compared items | 214 | 125 |
| Archive return codes checked | 428 | 250 |
| Archive verdict lists checked | 428 | 250 |

| Image | Recorded bytes | Recorded mtime |
| --- | ---: | --- |
| Native | 5006336 | 2026-11-24T16:42:10+00:00 |
| AOT | 6685696 | 2026-11-21T07:14:55+00:00 |

| Suite | Per-item CSV | Differences CSV | Counts | Execution, queue receipts, commands, guest records |
| --- | --- | --- | --- | --- |
| kselftest | [125 items](kselftest/results.csv) | [1 item](kselftest/differences.csv) | [summary](kselftest/summary.json) | [execution](kselftest/execution.json) |
| LTP | [214 items](ltp/results.csv) | [0 items](ltp/differences.csv) | [summary](ltp/summary.json) | [execution](ltp/execution.json) |

| Suite | Raw directory | Native archive bytes | AOT archive bytes |
| --- | --- | ---: | ---: |
| kselftest | /workspaces/store/trees/edit-loop-native/raw/final-image-kselftest-20261202 | 50737 | 209158 |
| LTP | /workspaces/store/trees/edit-loop-native/raw/final-image-ltp-20261202 | 38923 | 38906 |

| Preparation job | Return code | LTP selected | kselftest selected | kselftest missing | LTP host dry-run rc | kselftest host dry-run rc |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3423 | 1 | 214 | 92 | 33 | | |
| 3425 | 0 | 214 | 125 | 0 | 0 | 0 |

| Record | File |
| --- | --- |
| Aggregate counts | [summary.csv](summary.csv) |
| All differing items | [differences.csv](differences.csv) |
| Preparation | [preparation.json](preparation.json) |
| Run submissions | [runs.json](runs.json) |
| Parameters and test input preparation | [config.json](config.json) |
| Original 214-item list | [ltp-items.txt](ltp-items.txt) |
| Original 125-item list | [kselftest-items.txt](kselftest-items.txt) |

## x86__mov_ss_trap_64

| Job | Arm | rc | Output bytes | EFLAGS.RF=0 lines | EFLAGS.RF=1 lines | Output |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 3428 | Native | 0 | 964 | 6 | 1 | [gzip](movss-3428-native.out.gz) |
| 3428 | AOT | 143 | 53272678 | 1268383 | 0 | [gzip](movss-3428-aot.out.gz) |

| Record | File |
| --- | --- |
| Definition/section/object mapping | [CSV](movss-definitions.csv) |
| Native component preparation | [script](movss-prepare.py) |
| Host dry run, guest executions 0 | [JSON](movss-dry-run.json) |

| Source | Definition | Statement |
| --- | --- | --- |
| arch/x86/kernel/hw_breakpoint.c:563 | hw_breakpoint_handler | args->regs->flags \|= X86_EFLAGS_RF |
| arch/x86/kernel/hw_breakpoint.c:587 | hw_breakpoint_exceptions_notify | return hw_breakpoint_handler(data) |

