# Refusal and load-outcome records

These experiments distinguish preparation failures, normal-verifier answers, trusted loading, publication and real workload completion. The retained comparisons keep actual compiler and loader errors visible.

[results.csv](results.csv) contains five scoped records. The w2-control KVM transaction returns0,publishes/restores7,083entries and records105verified,5,845trusted and16,728native definitions. The separate w2-actual-link attempt returns-2 with0published entries because a required symbol is missing. The aot-control image has148verified/2,460trusted/20,601native definitions and11matching workloads. These named runs retain their own denominators; their table supplies run identifiers rather than queue job IDs.

Generate one current classification report from existing load diagnostics:

```sh
python3 -m tools.eval.refusals --tree /workspaces/store/trees/edit-loop-native --out results/refusal-classes
```

This command reads retained loader outcomes; it loads no component or guest. A fresh load uses the existing exporter and its matching object/image inputs. Original raw roots include `results/norefuse/w2-transaction`, `results/norefuse/w2-actual-link` and `results/norefuse/aot-boot`. [analysis.md](analysis.md), [configuration](config.json) and [controls](control-results.csv) retain first causes and scope. Trusted execution supplies isolation without normal-verifier proof.
