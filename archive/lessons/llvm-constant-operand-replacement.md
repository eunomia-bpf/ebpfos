# Replacing LLVM constant operands

LLVM shares constant values internally. Changing a constant operand with `Use::set` can corrupt that shared state. Use `Value::replaceUsesWithIf` when changing address operands while preserving direct calls; LLVM rebuilds the affected constants.

SECTION hit allocator failures while packaging native function addresses held in constant tables. The fixed shared symbol-address path passes the constant-table regression and the complete changed-source packaging step. Real KVM export and linked native comparison also pass. Raw diagnostics and controls are under `results/section/native-function-address-*`; the experiment record is [SECTION results](../../experiments/aot/section/results.csv).

The COMPILER original-entry extension (`43df0040b1`) regressed the same rule by
collecting `Use` pointers and setting operands directly. Minimal rung packaging
then aborted in `acpi_mp_setup_reset` and segfaulted in `common_cpu_up`, although
the previous pinned packager accepted identical retained inputs. Keep the
address-use predicate, but pass it to LLVM's constant-aware replacement API
for every definition/declaration spelling and alias. The existing source-import
item now includes nested shared expressions as well as direct uses. The
[regression PoC](../../experiments/p-compiler/constant-address-users/analysis.md)
retains the reduced crash, actual source success and matching native32 KVM
load/export; complete rung load/boot remains pending.
