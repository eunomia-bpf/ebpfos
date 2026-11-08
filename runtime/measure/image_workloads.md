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

Optional `baseline_arms` maps additional arm names to shell `setup` and
`teardown` lines, for example installing and disabling an upstream livepatch
or starting and stopping `scx_simple`. Each arm runs the same workloads in
its own boot. Teardown runs after the workload even when the workload fails;
a failed teardown fails that boot. `cycles` repeats the complete comparison,
rotating arm order by one each cycle. Raw directories and CSV rows retain
the cycle and arm. Every additional arm's output is compared with the native
arm from its own cycle.

Each workload has a simple `name` and an `argv` array. Output is compared
byte for byte by default. For timed CSV output, `stable_csv_columns` names
the result columns to compare and `elapsed_column` names the nanosecond
column. `elapsed_unit` defaults to nanoseconds; seconds, milliseconds and
microseconds are converted from decimal text into the nanosecond output column.
This preserves the source timer's precision: a two-decimal seconds record still
has 10 ms resolution. Optional `operations` and `unit` describe that measurement window.
`timing_csv` can name a separate file under `/output`, keeping the complete
workload output available for comparison. For a CSV with a header,
`elapsed_field` selects its nanosecond field instead of `elapsed_column`.
For example, the existing low-level syscall workload emits one CSV row
whose first three columns are stable, whose fourth is elapsed nanoseconds,
and whose operation count is 32769. Its per-operation average includes the
entire measured syscall workload, not an isolated kernel function's cost.

Build the shared userspace probe with
`make -f runtime/measure/Makefile T=/workspaces/store/trees/edit-loop-native`.
It reuses `T/inputs/workloads/low-level`; make recompiles only changed source.
The caller holds the tree lock while building or reading these inputs.

`low-level syscall-cost` measures 1,048,576 `getpid` calls on one allowed
CPU. Its timer surrounds only the call loop; affinity setup and the result
check happen outside it. The first three CSV columns remain comparable
across boots. The average includes the userspace loop and libc's syscall
wrapper. Repeated cases retain individual samples. This measures calls in
the configured mixed image, including its declared native functions; it
does not establish that the syscall handler itself ran as eBPF.

`image_call_probe.c` supplies a native module caller for the original `lcm`
export, which belongs to the prepared trusted set. Module insertion records
one batch of 131,072 varying calls, with preemption disabled and interrupts
enabled. The module exposes its checksum, call count and elapsed nanoseconds
in sysfs. Compare checksums across arms and divide elapsed time by the call
count; the window includes the common loop and XOR. This measures the whole
function including its original native imports, without subtracting an
empty loop or claiming an isolated entry-jump cost.

BusyBox commands and the existing low-level page-fault/context-switch
workloads can run through the same command. Those workloads do not prove
that their kernel paths were compiled; that requires a complete linked
image and separate execution evidence.

`low-level file-mask` checks the previous `umask` value, masking of high
argument bits, the resulting mode of a newly created file and restoration
of the original mask. Compare its first three CSV columns; its fourth is
elapsed time. This is a functional state check. A compiled syscall claim
also needs the actual program-load, publication and restoration receipt.
