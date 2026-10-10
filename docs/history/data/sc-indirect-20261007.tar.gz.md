# sc-indirect-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-indirect-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc indirect 20261007 experiment output.

Recorded invocation/tool observation (`sc-indirect-20261007/static-controls/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-indirect-20261007/lower.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-indirect-20261007/static-controls/lowered.bc -disable-output

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-indirect-20261007/kvm.log` | `diagnostic` | if 'OPS_RC=0' not in text: raise RuntimeError(f'{mode} failed: {path}') |
| `sc-indirect-20261007/kvm.log` | `diagnostic` | RuntimeError: bpf failed: /workspaces/repository/results/sc-ops-kvm-20261007/bpf-kvm.log |
| `sc-indirect-20261007/kvm-data.log` | `diagnostic` | if 'OPS_RC=0' not in text: raise RuntimeError(f'{mode} failed: {path}') |
| `sc-indirect-20261007/kvm-data.log` | `diagnostic` | RuntimeError: bpf failed: /workspaces/repository/results/sc-ops-kvm-data-20261007/bpf-kvm.log |
| `sc-indirect-20261007/controls.log` | `diagnostic` | Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass |
| `sc-indirect-20261007/kvm-final.log` | `diagnostic` | if 'OPS_RC=0' not in text: raise RuntimeError(f'{mode} failed: {path}') |


[Key extract](sc-indirect-20261007.tar.gz.key.csv): 4,513 rows, 499,092 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 144 regular members; 67 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-indirect-20261007/discovery.json: 118614299 sc-indirect-20261007/static-current-census.json: 143624676 sc-indirect-20261007/lowered-census.json: 143629255 Full limitation fields are in the CSV.

