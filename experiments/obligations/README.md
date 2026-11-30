# Changed-version source obligations

These standalone analyses report shared effects, synchronization, old-state acceptance and recorded verification evidence for changed versions. They read retained source and publication inputs without participating in runtime admission.

The [inventory report](analysis.md) contains 19 versions and 76 independent obligation rows: 5 discharged published-verdict rows and 71 open rows. All 57 source-pair obligations remain open because the corresponding production LLVM pairs are absent from the published case records. The [controls](controls.csv) record 18 passing host controls. Composition job1812's four versions executed trusted with proof_skipped=1; their receipt label alone supplies no normal-verifier proof. Formal confirmation job1164/trial1795318882891577704 returns 0.

Reproduce one source-analysis report after building the existing standalone tools:

```sh
make -C verifier -j4 obligation-tools
python3 -m verifier.tools.componentizer.effects.obligations --config experiments/obligations/config.json --reader .build/verifier/source-effects --checker .build/verifier/contract/contract --out results/obligations/inventory-example
```

The command is a host source-analysis run, not a KVM execution or application-performance result. [config.json](config.json) names every selected version and its actual evidence. [report.json](report.json) retains premise associations and missing-input explanations.

Original raw control attempts are `results/obligations/controls-01`, `controls-02` and `controls-03`; inventory attempts are `results/obligations/inventory/run-0` and `run-1`. Raw production IR and generated tools are separate prerequisites, not invented from C fixtures. Source extraction and bindings remain part of the stated trust boundary.
