# Reproduction

Use a fresh output directory under results/. Read RT's retained component IR,
fields, entry sites and matching native image in place; run.py records those
paths. There is no canonical image/IR/BTF copy and no whole-image compilation.
LLVM/Clang18 and RT's matching static libbpf are required.

```sh
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage build --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/controls.py --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage arithmetic --form native --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage arithmetic --form compiled-05 --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage dump --form baseline --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage dump --form digits --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage dump --form inline --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage context-all --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --stage switch --form inline --out results/<fresh-run>
python3 experiments/proto/archive/performance/sched-wide-digit-division/report.py --out results/<fresh-run>
```

For this publication an earlier two-form replacement-context guest adds two
successful loads before the final three-form guest; a fresh recipe needs only
the latter. report.py preserves whichever actual receipts exist. Initial
failed fixture attempts are not prerequisites or admission/execution credit.
The final syscall arithmetic fixture uses no data/repeat/duration parameters;
it records complete outputs and does not collect timing.

The whole-object limit qualification in README applies to the retained image.
A future replay must use one coherent image/compiler/binding set at the
required upstream limits; do not mix a budget header into a different kernel.
