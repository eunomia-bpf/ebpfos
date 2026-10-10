# Bare tracepoints generated names with a `_tp` suffix

The [private-stack entry prototype](../../experiments/proto/private-stack-entry/README.md)
initially declared a module's bare hooks with
`DECLARE_TRACE(px3_private_task, ...)` and called `trace_px3_private_task`.
GCC Kbuild rejected the call as an implicit declaration, suggesting
`trace_px3_private_task_tp`. The compressed build failure is retained under
`results/px3-private-stack-entry-20261010-01/`; no guest execution occurred
in that attempt.

The configured kernel headers append `_tp` in `DECLARE_TRACE`,
`trace/define_trace.h` and `trace/bpf_probe.h`. Consequently both the native
call and the raw-tracepoint attach name require the suffix. Using
`trace_px3_private_task_tp` and attaching `px3_private_task_tp` built and
executed through the actual module tracepoint in the final KVM run `-04`.
The native module disassembly retains those generated symbols.

Inference: an event declaration's source argument is not always its callable
or attachment name. Checking the configured macros and native selftest costs
little and prevents confusing a fixture name failure with a BPF admission or
context failure. Changing this prototype's names corrected its setup; no
product matcher or kernel source was changed. [AGENTS.md](../../AGENTS.md)
owns honest execution attribution and [Design P2/P7](../design.md) owns generic
compilation and actual entry contracts. This is a fact about these configured
headers, not a naming promise for every Linux version.
