# p-asm-induction-preparation-build-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-asm-induction-preparation-build-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Saved host compiler preparation logs for the assembly induction cohort. Original context: [assembly batch history](../2026-10-08-assembly-batch-before-short-report.md). Every regular member is gzip-compressed text named after its build target, including `.so.gz`, `driver.gz` and `units.gz`. Each decoded first line records the command's `argv` and `rc`, followed by any compiler diagnostics. These members are not compiled objects.

## Current record

| Saved command | Result | Evidence scope |
| --- | --- | --- |
| `clang++-18` SC `bindings.so` preparation | `rc=1`; DWARF tag constants unavailable in `llvm::dwarf`; `normalizePrivateParameters` unavailable in `ebpfos` | Host compiler failure |
| Other saved preparation commands | Recorded `rc=0` | Host process return codes only |

[Key extract](p-asm-induction-preparation-build-20261008.tar.gz.key.csv) preserves every saved invocation, return code and nonempty compiler diagnostic with decoded source-line numbers. Canonical input paths remain recorded references; no IR, BTF or image was copied. Exact compiler/image binaries are not established beyond the command text. The historical report calls this concurrent SC preparation; these logs do not independently establish concurrency as the cause.

## Extraction correction

The earlier extract said no observations were recovered because target-named gzip logs were not selected as text. Reading each member resolves that omission. Failure remains failure; other return codes do not validate artifacts or supply guest execution, stock admission, Linux coverage or differential results. The [lesson](../../lessons/relocated-build-inputs.md#target-named-build-log-selection) records the trap. No compiler rule or generic reader was changed.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `6cba30ea`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
