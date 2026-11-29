# Item 12: 103 fix pairs

## Question

Frozen verifier verdicts before/after; pre-fix refusal versus changed hunk.

## Setup

| field | value |
| --- | --- |
| kernel | `c6426300d83284b1a41d6fc039ca20944912e017` |
| image/base | frozen Native |
| evidence mode | existing direct-loader records |
| pairs | 103 |
| version slots | 206 |
| new builds/replays for this record | 0 |

## Verdict groups

| before | after | pairs |
| --- | --- | ---: |
| `inputs_unavailable` | `inputs_unavailable` | 14 |
| `load_infrastructure` | `incomplete` | 1 |
| `load_infrastructure` | `load_infrastructure` | 3 |
| `rejected` | `rejected` | 67 |
| `rejected` | `verified` | 1 |
| `verified` | `verified` | 17 |
| total | | 103 |

Fully decided: 85. Load-undecided: 18.

## Refusal locations

| pair | function | before | after | instruction before/after | source before/after | changed-hunk relation |
| ---: | --- | --- | --- | --- | --- | --- |
| 60 | `__check_buffer_access` | `rejected` | `verified` | `8` / none | `include/linux/bpf_verifier.h:754` / none | `FILE_UNCHANGED`; pre-fix match `0` |
| 101 | `bpf_bprintf_prepare` | `rejected` | `rejected` | `61` / `61` | `kernel/bpf/helpers.c:848` / `kernel/bpf/helpers.c:848` | old `848,1`; new `848,7`; both inside |

Pair 101: raw/display line deltas `0,0`; different source coordinates `0`; same source-line text `0`. Coordinates remain version-specific; line-text inequality alone does not establish a different statement site.

## Open correspondences

| named cause | pairs |
| --- | ---: |
| `CODEGEN_COMPILETIME_ASSERT` | 1 |
| `FRONTEND_TYPE_CORRESPONDENCE` | 12 |
| `GUEST_OOM` | 3 |
| `NATIVE_OR_PROVIDER_SYMBOL_MISSING` | 1 |
| `OLDER_VERDICT_LOG_UNAVAILABLE_RAW_PATH_ABSENT` | 26 |
| `REFUSED_INSTRUCTION_INDEX_UNAVAILABLE` | 4 |
| `SOURCE_FUNCTION_NOT_EMITTED` | 1 |
| `SOURCE_LOCATION_UNAVAILABLE` | 6 |
| total | 54 |

Every open pair, its before/after verdict and its named cause: [open-correspondences.csv](open-correspondences.csv). Load-undecided details: [undecided-pair-causes.csv](undecided-pair-causes.csv).

## Limits

26 pairs: older verdict log unavailable (raw path absent). Step 2 is closed as unavailable on the coordinator instruction of 2026-11-29 12:40 UTC. Retrieved logs remain `0/26`; admission records are retained separately and do not replace the original census logs.

18 pairs retain named load causes. The 54 open correspondences comprise 36 refused-before locations without a completed mapping and 18 undetermined before verdicts. They are not counted as confirmed matches or as confirmed nonmatches.

## Final observed count

| partition | pairs |
| --- | ---: |
| confirmed pre-fix refusal in changed hunk | 1 |
| confirmed pre-fix refusal outside changed hunk | 31 |
| before verified | 17 |
| refusal-location correspondence open | 36 |
| before verdict undetermined | 18 |
| total | 103 |

Final confirmed observed count: **1**, pair **101**. Open correspondences: **54**. This count reports the existing evidence; it does not assert that all 103 correspondences were resolved.

## Records

- [Pair verdicts](native-formals-evidence-20261129/pair-verdicts.csv)
- [Pair 101 numeric locations](pair-101-refusal-sites.csv)
- [Older-log closure](older-log-retrieval.csv)
- [Count fields and scope](pre-fix-hunk-count.csv)

Pair 95: `copy_process`; job 2660 rc 0; old/new `rejected`/-13; PC 25; kernel/fork.c compiled 2020, old 2010; old hunks 1952,3 and 2341,4; match 0. Native-formals producer job 2659 remains the single component input.

2026-11-29 callback-provider:

- 2669: STALE_PRODUCER; 2674: UNITS_REFRESH/0; 2675: PRODUCER/0; 2676: NATIVE_REPLAY/0.
- DF097 old/new: txdone_hrtimer + fw_mbox_index_xlate local; LOAD_INFRASTRUCTURE/-2 con_mutex. Native data absent: con_mutex, mbox_cons; IMAGE_NATIVE_FROZEN.
- callback-provider-producer.csv; callback-provider-native-gaps.csv; callback-provider-evidence-20261129/pair-verdicts.csv.
- 103 pairs: 85 DECIDED; 18 OPEN. Remaining pairs: TYPE_CORRESPONDENCE 12; SOURCE_ENTRY 1; CODEGEN 1; NATIVE_DATA_ABSENT 1; GUEST_OOM 3. No image, Native, kernel or benchmark changes.
- Pre-fix refusal correspondence: 1 CONFIRMED_HUNK_MATCH; 31 CONFIRMED_HUNK_NONMATCH; 36 LOCATION_OPEN. The confirmed count is 1; unresolved locations remain open.

2026-11-29 subprogram-refusal:

- d6ad010acd + f976b87410: normalized loaded instruction ranges; program_inputs/refusal_location; no verdict change or cohort replay.
- 2682: TEST_ENTRYPOINT_MODULE/1; 2683: HOST_PROOF/0; 2684: RETAINED_REPORT/0.
- subprogram-evidence-20261129/pair-verdicts.csv; subprogram-refusal-sites.csv: pairs 13, 14, 20, 34, 70; five HUNK_NONMATCH correspondences closed from retained KVM captures and source overlays.
- 103 pairs: 85 DECIDED; 18 OPEN. Pre-fix refusal: 1 CONFIRMED_HUNK_MATCH; 36 CONFIRMED_HUNK_NONMATCH; 31 LOCATION_OPEN (26 RETAINED_LOG_UNAVAILABLE, 4 INSTRUCTION_INDEX_UNAVAILABLE, 1 DEBUG_LINE_ZERO).
- The confirmed hunk-match count remains 1; 49 pairs retain an open verdict or refusal-location correspondence.

2026-11-29 native-provider:

- b25bb140bb + 8e7f52255c: Native-provider address failures retained as load gaps; raw verdict codes unchanged; load-complete definitions unchanged.
- 2687: HOST_PROOF/0; 2688: RETAINED_REPORT/0. native-provider-evidence-20261129/pair-verdicts.csv; native-provider-gaps.csv; unindexed-verdicts.csv.
- CORRECTION: pair64 getconsxy and pair94 hidinput_report_event old/new return -22 before instruction checking. The prior load-complete count 85 included these two pairs; the corrected count is 83/103. Raw verdict-pair count: 85/103. Incomplete loads/generated versions: 20 pairs.
- getconsxy/hidinput_report_event: Native symbol absent; shared Source entry absent; frozen CONFIG_VT/CONFIG_INPUT disabled. No image, kernel, Native or configuration changes.
- Pair100: COMPILETIME_MINMAX_SIGNEDNESS, __compiletime_assert_612; old/new compiled source lines 586/590. Pairs0/63: CALL_GRAPH_RECURSION, no instruction index. These are not instruction-to-hunk correspondences.
- Pre-fix hunk matches confirmed: 1; nonmatches confirmed: 36; raw refusal locations open: 31. ARCHIVE_CONNECT/255/CONNECT_TIMEOUT; 26 retained-log paths remain unavailable. No cohort replay.

2026-11-29 refusal-scope:

- Question: refusal instruction applicability. Setup: unchanged frozen Native, kernel and verifier; retained syscall captures and final-isolation entry diagnostics; no new cohort replay.
- cf7832ee80 + 470fa4ab06: explicit instruction indexes retain priority; program refusals are separate from unknown instruction locations. 2693 HOST_PROOF/0; 2695 RETAINED_REPORT/0; 2696 LEGACY_RETAINED_REPORT/0.
- retained-scope-evidence-20261129/pair-verdicts.csv: raw verdict codes unchanged; raw verdict pairs 85/103; complete-input verdict pairs 83/103; incomplete pairs 20.

| Pre-fix refusal correspondence | Pairs |
| --- | ---: |
| INSTRUCTION_HUNK_MATCH | 1 |
| INSTRUCTION_HUNK_NONMATCH | 36 |
| PROGRAM_LEVEL_REFUSAL | 7 |
| INSTRUCTION_LOCATION_UNAVAILABLE | 24 |

- PROGRAM_LEVEL_REFUSAL: pairs0/18/19/23/63 CALL_GRAPH_RECURSION; pairs64/94 KERNEL_NATIVE_PROVIDER_ABSENT. These recorded program-level decisions provide no instruction-level refusal index; they are not counted as instruction-hunk nonmatches. The Native-provider gaps remain open.
- Limits: 23 retained instruction traces unavailable; pair21 DEBUG_LINE_ZERO; 20 incomplete-input pairs. The confirmed hunk-match count remains 1, with 44 pairs retaining an open load or instruction-location correspondence.
- projection-context.csv: pair100 old/new return prefixes, argument lists and bodies equal their retained originals. COMPILETIME_MINMAX_SIGNEDNESS remains unresolved; no header or compiler-option changes.
- archived-instruction-evidence.csv: 52 version slots, 44 stderr members present, no parsed instruction index. Summary counters do not identify a refused instruction.


### 2026-11-29：mbox_controller_register 存储对应

问题：第 97 对的两个版本能否在保留版本存储定义后完成加载，并得到冻结验证器的指令级结果。

设置：沿用 103 对的生产与直接加载路径，内核 c6426300d8、Native 和镜像均保持冻结。版本存储由现有组件生产器导出；Source 导入保留 ebpfos.version.storage 初始化器。现有输入记录同时跟踪编译对象时间及 Native 类型输入。2746 的三项针对性测试通过；2747 生产两个版本，准备对象和包均保留 Native 导出与初始化数据，原两项未定义存储引用为零。2749 仅重放第 97 对一次；2750 合并保留结果。

| 配对 | 旧版代码 | 新版代码 | 旧版拒绝指令 | 源文件与行 | 改动命中 |
| --- | --- | --- | --- | --- | --- |
| 97 | REJECTED / -13 | REJECTED / -13 | 55 | include/linux/list.h:191 | 0 |

结果：两个版本均完成加载后发生指令级拒绝；拒绝位置在未改动文件中。当前完整加载为 84/103，对应加载缺口 19 对；取得原始双侧代码为 86 对。旧版原始代码为拒绝 69、接受 17、未取得 17。确认改动命中 1、确认不命中 37、指令位置未定 24，另有程序级拒绝 7。尚未解决的配对并集为 43。

限制：保留的旧日志仍有 23 对没有拒绝指令位置，另 1 对源行号为零；19 对加载缺口仍未关闭。确认命中数 1 仅为已观察结果，不代表所有配对的对应关系已经确定。

结论：第 97 对的 Native 存储加载缺口关闭，两侧均为 REJECTED；本次修复没有增加确认改动命中。逐对代码、指令及行号见 source-native-storage-evidence-20261129/pair-verdicts.csv，原始加载输出保留在树的 replay-source-native-storage 目录。

加载缺口的配置上下文另见 frozen-component-context-20261129.csv：12 对前端缺口对应的组件在冻结 Kbuild 配置中未启用；第 32 对目标函数受关闭的 CONFIG_PROC_PAGE_MONITOR 控制。第 33、35 对的前端日志为头文件备用定义重定义，当前 CONFIG_ACPI_CPPC_LIB 未设置，相关头文件位置为 234、209。该表记录 13 对的双侧配置与声明上下文，不替代加载结果；未改动配置，也未再次执行这些配对。

## 2026-11-29 RETAINED_DIAGNOSTICS

| code | count |
|---|---:|
| PAIRS | 103 |
| LOAD_COMPLETE | 85 |
| VERDICT_PAIRS | 87 |
| LOAD_OPEN | 18 |
| HUNK_MATCH_CONFIRMED | 1 |
| HUNK_NONMATCH_CONFIRMED | 60 |
| CORRESPONDENCE_OPEN | 2 |
| FINAL_COUNT_AVAILABLE | 0 |

`KVM2813_RC0`, `REPORT2815_RC1`, `REPORT2827_RC0`, `REPORT2829_RC0`. `REPORT2815`: `UnboundLocalError`, `recover.py:435`; `REPORT2829`: `SUMMARY_VALUE_TYPES`.

`TYPE_CORRESPONDENCE=12`, `SOURCE_ENTRY=1`, `NATIVE_OR_PROVIDER_SYMBOL=2`, `GUEST_OOM=3`. `FROZEN_CONFIG`, `NATIVE_SYMBOL_ABSENT`, `GUEST_OOM`: `LOAD_OPEN`; `HUNK_CONFIRMED` excludes `LOAD_OPEN`.

`trace_event_update_all`: `PC18`, `NO_INSTRUCTION_LOCATION`; `rb_iter_reset`: `PC1`, `kernel/trace/ring_buffer.c:5422`, `TYPE_CORRESPONDENCE`. `bpf_bprintf_prepare`: `PC61`, `kernel/bpf/helpers.c:848`, `OLD_HUNK=848,1`, `NEW_HUNK=848,7`, `HUNK_MATCH=1`.

[retained-log-evidence-20261129/pair-verdicts.csv](retained-log-evidence-20261129/pair-verdicts.csv), [retained-log-evidence-20261129/version-load-gap-counts.csv](retained-log-evidence-20261129/version-load-gap-counts.csv).

## 2026-11-29 CORRESPONDENCE_LIMITS

`SUMMARY_PROOF2831_RC0`: `HUNK_MATCH_CONFIRMED=1`, `HUNK_NONMATCH_CONFIRMED=60`, `FINAL_COUNT_AVAILABLE=0`.

| pair | function | instruction | compiled line | historical span | projected span | code |
|---:|---|---:|---:|---|---|---|
| 21 | trace_event_update_all | 18 | 0 | | | DEBUG_LINE_ZERO |
| 85 | rb_iter_reset | 1 | 5422 | 5281,0 | 5421,5 | PROJECTION_INSERT |

[correspondence-gap-evidence-20261129.csv](correspondence-gap-evidence-20261129.csv).

`LOAD_OPEN=18`: `FROZEN_CONFIG_CONTEXT=13`, `FROZEN_NATIVE_PROVIDER=2`, `GUEST_OOM=3`. `CORRESPONDENCE_OPEN=2`. `FINAL_TOTAL_UNAVAILABLE`.

## 2026-11-29 OOM_STATE_ALLOCATION

| pair | function | first capture instructions | guest MiB | run OOM kills | code |
|---:|---|---:|---:|---:|---|
| 28 | regex_match_full | 35 | 6144 | 3 | VERIFIER_STATE_ALLOCATION_OOM |
| 49 | __trace_probe_log_err | 108 | 6144 | 3 | VERIFIER_STATE_ALLOCATION_OOM |
| 91 | internal_create_group | 249 | 6144 | 3 | VERIFIER_STATE_ALLOCATION_OOM |

`bpf_check`, `do_check_insn`, `push_stack`, `bpf_copy_verifier_state`. `KERNEL_STACK_SCOPE=RUN`, `FIRST_CAPTURE_SCOPE=ATTEMPT000001`, `VERDICT_OPEN`, `GUEST_OOM=3`, `LOAD_OPEN=18`, `CORRESPONDENCE_OPEN=2`, `FINAL_TOTAL_UNAVAILABLE`.

[oom-state-allocation-evidence-20261129.csv](oom-state-allocation-evidence-20261129.csv).
