# Evaluation tools

`whole_image/run.py` compiles the whole image and orchestrates stock-verifier
admission. `whole_image/link_census.py` schedules compilation and checks in-place
bindings through the shared runtime. Reports and small extracts remain under
`experiments/wk-whole-kernel/`; raw evidence remains under `results/`.

The change study uses `change_study.py`, `change_study_bindings.py` and
`change_study_update.py`. `evaluate_changes.py`, `native_change_study.py` and
`stable_compatibility.py` provide the existing evaluation commands.

Run commands from the repository root, for example:

```sh
python3 tools/eval/whole_image/run.py --help
python3 -m tools.eval.whole_image.link_census --help
python3 tools/eval/change_study.py --help
python3 -m unittest discover -s tools/eval -p 'test_*.py'
python3 -m unittest discover -s tools/eval/whole_image -p 'test_*.py'
```

The organization [report](../../experiments/org-20261025/eval/analysis.md)
retains the pre-existing failures and the comparison with the original suites.
Historical snapshots retain their recorded compiler and data; replay resolves
the snapshot's source layout without replacing its compiler.

`binding_domains.py` measures syscall, object and asynchronous binding domains from retained whole-image inputs; its output is static evidence, not binding admission.

`whole_image/tiers.py` projects saved outcomes by each function's explicit
`verifier_scope_options` list (`A` through `F`). An empty list means no scope
option is recorded as required; an absent or invalid list stays `unrecorded`.
Neither value establishes the original fully proven definition. Source
admission, source closure and checked entry bindings have separate columns.
The entry census writes the projection in its report's `tiers/` directory.
A standalone projection is:

```sh
python3 -m tools.eval.whole_image.tiers --source RUN/per-function.jsonl.gz \
  --entries ENTRY_RUN/per-function.jsonl.gz --out REPORT/tiers
```

Pass `--frozen results/p-preserve-native-imports-20261025/frozen-names.json.gz`
to project retained and lost bindings for both saved in-place name lists.
The full entry census includes those tables automatically; diagnostics do not.
