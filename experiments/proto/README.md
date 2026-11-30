# Focused mechanism prototypes

This family records small source,storage,call and execution experiments. Each prototype retains the construction boundary,actual verifier decision and finite execution oracle separately.

[The typed-global context run](archive/typed-memory/typed-global-call-contexts/analysis.md),named `proto-typed-global-contexts-20261014-02`,independently verifies3unchanged Linux definitions and3typed callers. Compiled and native guests each make768calls,with all9result words matching per corresponding case. The definitions require48/7,972/72processed instructions. Byte-map arms are rejected before their definitions are checked. This supplies finite typed-object execution evidence for the stated permission/accounting/empty-queue cases.

Reproduce the retained raw-result extraction:

```sh
python3 experiments/proto/archive/typed-memory/typed-global-call-contexts/report.py
```

This existing report reads the original `results/proto-typed-global-contexts-20261014-02/` bundle and rewrites that prototype's extracts;it starts no guest. [Differential rows](archive/typed-memory/typed-global-call-contexts/differential.csv) and [verdicts](archive/typed-memory/typed-global-call-contexts/verdicts.csv) are committed. The earlier incomplete -01 attempt remains in raw history. The report has a named raw-run identity rather than a queue job number. Broader workloads and arbitrary object construction retain their own obligations.
