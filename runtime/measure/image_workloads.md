# Native and entry-linked workload comparison

`python3 -m tools.eval image-workloads --config CONFIG.json --out results/RUN`
boots the same source-built kernel separately for each arm. The native arm
runs the workload directly. The linked arm uses the prepared
[image transaction](../link/image.md), runs the same workload and restores
the entries. Raw output and both timing and comparison CSVs remain in RUN.

The config supplies `kernel_image`, `loader`, `bundle` (the prepared image
directory), a `files` map, optional shell `setup` lines and `workloads`.
An optional `module` selects module targets. `coverage` names the actual
tested scope, such as `module_fixture_only`; a partial binding does not
establish whole-kernel execution.

Each workload has a simple `name` and an `argv` array. Output is compared
byte for byte by default. For timed CSV output, `stable_csv_columns` names
the result columns to compare and `elapsed_column` names the nanosecond
column. Optional `operations` and `unit` describe that measurement window.
For example, the existing low-level syscall workload emits one CSV row
whose first three columns are stable, whose fourth is elapsed nanoseconds,
and whose operation count is 32769. Its per-operation average includes the
entire measured syscall workload, not an isolated kernel function's cost.

BusyBox commands and the existing low-level page-fault/context-switch
workloads can run through the same command. Those workloads do not prove
that their kernel paths were compiled; that requires a complete linked
image and separate execution evidence.
