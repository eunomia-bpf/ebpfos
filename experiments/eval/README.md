# Evaluation records

This family retains evaluator tables and finite process/version studies. [The collection report](analysis.md) identifies 39 root CSV tables with 39 stored root records: one saved pointer and 38 filesystem-retirement records. Its referenced historical result contains 4,113 rows, including 912 job-kind rows. These are stored-record counts, not counts of independent experiments or successful kernel calls. There is no single producing job for the collection; original records retain their own job and scope fields.

Generate one current receipt-backed overview using the existing reporting command:

```sh
python3 -m tools.eval function-table --output results/evaluation-overview.md --extract results/evaluation-receipts.csv
```

This is a report run: it reads retained receipts and does not start a guest or compile a kernel. Raw execution inputs remain at the locations named by each source row. [CURRENT.csv](CURRENT.csv) preserves the historical table pointer, including two trusted native replacement functions; its execution-trust field remains separate from normal verification.

Current evaluation code and command details are in [the evaluation tools documentation](../../tools/eval/README.md); [the generated function table](../../docs/function-status.md) shows receipt-backed results. [The historical collection](../../archive/experiments/eval/README.md) and [retained table scopes](analysis.md) preserve the earlier measurements and their original cohorts. These references supply provenance in addition to this family's concrete collection scope and reporting command.
