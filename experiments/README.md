# Experiments

Current experiment configurations and retained inputs stay at their recorded paths. Receipt-backed verdicts are in [the generated function table](../docs/function-status.md); experiment scope and architecture are described in [implementation.md](../docs/implementation.md).

| Directory | Work |
|---|---|
| [aot](aot/README.md) | Ahead-of-time image linking and boot comparisons |
| [asmjit](asmjit/README.md) | Native instruction transport controls |
| [case1-per-process-config](case1-per-process-config/README.md) | Per-process configuration and peer observations |
| [case2-unsafe-versions](case2-unsafe-versions/README.md) | Changed versions beside compilation |
| [case5-verified-view](case5-verified-view/README.md) | Container programs inside and outside a verified view |
| [correctness](correctness/README.md) | Retained LTP and kernel-selftest comparisons |
| [edit-loop](edit-loop/README.md) | Incremental compilation and image binding |
| [eval](eval/README.md) | Evaluation tables and retained reporting |
| [final-real-applications](final-real-applications/README.md) | Real application comparisons on retained images |
| [m2-busybox-set](m2-busybox-set/README.md) | Own-body and complete-closure counts |
| [measure](measure/README.md) | Six configured-image quantities |
| [norule](norule/README.md) | Historical source-rule inventory |
| [obligations](obligations/README.md) | Standalone changed-version source obligations |
| [p-asm-files](p-asm-files/README.md) | Assembly lifting and retained-object controls |
| [p-compiler](p-compiler/README.md) | Compiler emission and export qualification |
| [perf](perf/README.md) | Performance workloads and host observations |
| [proto](proto/README.md) | Focused mechanism prototypes |
| [refusals](refusals/README.md) | Preparation and verifier/load outcome classes |
| [rt-live](rt-live/README.md) | Live-entry activation and finite execution |
| [testclean](testclean/README.md) | Function checks and test-input records |
| [u-verifier](u-verifier/README.md) | Historical verifier-class comparisons |
| [unapproved-checks](unapproved-checks/README.md) | Source-policy cleanup records |
| [usecases](usecases/README.md) | Scoped application versions |
| [v-linking](v-linking/README.md) | Native entry linkage and invocation evidence |
| [v-verifier](v-verifier/README.md) | Type contracts and successor refusals |
| [verified-share-1502-1802](verified-share-1502-1802/README.md) | Exact-name census1502/1802 comparison |
| [verified-share-1802-1101](verified-share-1802-1101/README.md) | Exact-name census1802/1101 comparison |
| [verifier](verifier/README.md) | Normal-load and entry-ABI studies |
| [vpointer](vpointer/README.md) | Pointer provenance and physical entry ABI |
| [wk-busybox-open](wk-busybox-open/README.md) | BusyBox native-boundary extraction |
| [wk-change-rerun-20261026](wk-change-rerun-20261026/README.md) | Direct-mode upstream-fix rerun |
| [wk-change-study](wk-change-study/README.md) | Upstream changed-function study |
| [wk-module-cut](wk-module-cut/README.md) | Subsystem membership and module cuts |
| [wk-whole-kernel](wk-whole-kernel/README.md) | Whole-kernel census and closure records |

Historical experiment records are retained in [archive/experiments/](../archive/experiments/) and [archive/history/retired-experiments/](../archive/history/retired-experiments/). Their reports describe the original setup and conclusions. [Current result locations](../docs/evaluation/results-index.md) link to the reports used by the current work.

The current source-layout census lists [cross-directory script references](../archive/history/experiment-callers-2026-11-30.csv.gz) and [study materials](../archive/history/experiments-catalog-2026-11-30.csv.gz), with [counts](../archive/history/source-layout-2026-11-30.csv). These are the 2026-11-30 snapshot; literal references and missing local materials remain separate from execution results. Full command output and commit subjects are retained at `/workspaces/store/trees/edit-loop-native/raw/source-layout-20261130/`.

The [post-move script references](../archive/history/experiment-callers-after-moves-2026-11-30.csv.gz), [internal references](../archive/history/source-internal-references-after-moves-2026-11-30.csv.gz), and [study materials](../archive/history/experiments-catalog-after-moves-2026-11-30.csv.gz) retain the next snapshot alongside the first. The original 79 referenced code paths comprise 56 scripts and 23 source inputs. The post-move census contains 35 script paths and 613 named material gaps; three remaining references to already moved implementations were then updated. Both snapshots retain their numbers.


## Example results and reproduction

The family READMEs separate normal verification,trusted execution,publication and workload outcomes. Examples:jobs3065/3066 change the mount suite from1pass/5fail to6pass/0fail;job3085loads1verified/0trusted scheduler program;job3088records55,699.48Apache requests/s with p9914.91ms while its2-program graph has1verified/1trusted. The [functional table](case5-verified-view/upstream-tests.csv),[scheduler rows](perf/realtime/scheduler-scopes-20261130/ttwu-results.csv) and [Apache rows](usecases/uc1-specialized/nginx-http-20261128/apache-20261130/results.csv) retain all corresponding observations.

Commands run from the repository root with each experiment's recorded inputs. For one configured KVM workload comparison:

```sh
python3 -m tools.eval image-workloads --config experiments/aot/a3d/rung1/config.json --out results/experiment-example
```

Raw archives and generated kernel/application inputs are outside Git. Current application examples use `/workspaces/store/trees/edit-loop-native/raw/`;historical `results/...` paths refer to the original producing checkout. Each family names its exact raw run and prerequisites. A retained-data reader is labelled as such and supplies no new guest execution.
