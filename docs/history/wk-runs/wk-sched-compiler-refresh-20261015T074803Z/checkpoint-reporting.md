# Compiler-only checkpoints without verifier claims

The module reporter now publishes a checkpoint after all original module compile rows join. It reports named compile gains/losses against the previous complete same-module table, compiler first-stop classes, explicit mandatory assembly/opcode rows and terminal compile-receipt restores. Own-body admission, dependency admission and closure stay **pending**; terminal restores are not all stage-cache hits or saved time. No new whole-image batch is launched.

[9 passing module/report controls](checkpoint-controls.csv) include replay of the actual827-name scheduler compiler snapshot (518 compiled) against the later541-name compiled baseline:0 gains/23 losses, with both verifier metrics still pending. Removing one root refuses before any report is written. These are host readbacks of existing artifacts, not new compilation, KVM admission or causal rule comparisons.

The first replay exposed `ImportError: cannot import name message from run`: inserting the scoped helper directory ahead of the whole-image helpers selected the scoped `run.py` for `report.enrich_compiler_failures`. Keeping whole-image helpers first repairs both the checkpoint and the later final-result reporter. The compiler child and its input snapshot were never restarted. Actual new module counts are published only when its complete snapshot exists.

Raw: `results/wk-sched-compiler-refresh-20261015T074803Z/checkpoint-import-before.log.gz`, `checkpoint-import-after.log.gz`, `compiler-checkpoint-reporter-reload.json.gz`, `module-reporter.py.gz`, `compile-checkpoint.py.gz`. The reload and extraction add zero compiler/KVM calls and copy no canonical inputs. The existing whole-image batch remains active independently.
