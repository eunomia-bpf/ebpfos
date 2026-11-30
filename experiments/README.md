# Experiments

Current experiment configurations and retained inputs stay at their recorded paths. Receipt-backed verdicts are in [the generated function table](../docs/function-status.md); assignments are in [implementation.md](../docs/implementation.md).

| Directory | Work |
|---|---|
| [aot/](aot/) | Configured source ladder, runtime composition and AOT live replacement. |
| [measure/](measure/) | Measurement recipes, cohort selection and six-number outputs. |
| [perf/](perf/) | Native/AOT performance studies. |
| [usecases/](usecases/) | Scoped specialization and agent-proposed kernel changes. |
| [norule/](norule/) | Added-check removal records. |
| [testclean/](testclean/) | Test input configuration and cleanup records. |
| [verifier/](verifier/) | Verification investigations; standalone check implementation lives in [../verifier/](../verifier/README.md). |

Historical experiment families and retired aliases lead to [archive/experiments/](../archive/experiments/) and [archive/history/retired-experiments/](../archive/history/retired-experiments/). Their reports describe the original setup and conclusions. [Current result locations](../docs/results-index.md) link to the reports used by the current work.

The current source-layout census lists [cross-directory script references](../archive/history/experiment-callers-2026-11-30.csv.gz) and [study materials](../archive/history/experiments-catalog-2026-11-30.csv.gz), with [counts](../archive/history/source-layout-2026-11-30.csv). These are the 2026-11-30 snapshot; literal references and missing local materials remain separate from execution results. Full command output and commit subjects are retained at `/workspaces/store/trees/edit-loop-native/raw/source-layout-20261130/`.

The [post-move script references](../archive/history/experiment-callers-after-moves-2026-11-30.csv.gz), [internal references](../archive/history/source-internal-references-after-moves-2026-11-30.csv.gz), and [study materials](../archive/history/experiments-catalog-after-moves-2026-11-30.csv.gz) retain the next snapshot alongside the first. The original 79 referenced code paths comprise 56 scripts and 23 source inputs. The post-move census contains 35 script paths and 613 named material gaps; three remaining references to already moved implementations were then updated. Both snapshots retain their numbers.
