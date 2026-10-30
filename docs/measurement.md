# Measurement

All coverage numbers come from one framework, one command and one measurement agent (operator, 2026-10-29).

## The six numbers

Each measurement reports exactly these six numbers, for one kernel commit and configuration:

1. **Definitions.** The C function definitions in the configured image: the ELF function symbols that come from C source. Functions written in assembly source files and compiler-generated aliases are excluded. This is the denominator. Each rung of the configuration ladder (A3d) has its own denominator, and each rung is reported separately.
2. **Compiled.** Definitions the compiler emits as eBPF.
3. **Running as eBPF from boot.** Definitions whose eBPF body runs in the booted AOT image, verified or trusted. This counts only when the image boots in KVM and its BusyBox and evaluation outputs match native Linux.
4. **Verified.** Running definitions whose program the upstream verifier accepted.
5. **Live-replaceable.** Running definitions that can be replaced at run time through the entry-replacement link.
6. **Native.** Definitions that keep their native body. Each carries one cause from the shared cause list.

The trusted count is number 3 minus number 4. The per-definition rows, with tier and cause, are published with the numbers.

## Who runs it and when

- **The command** is `python3 -m tools.eval measure`. It builds the AOT image, boots it, compares the outputs and writes `experiments/measure/<YYYY-MM-DD>.csv` with the six numbers and the per-definition rows.
- **The MEASURE agent runs it**, when a schedule item finishes and otherwise at most once a day. MEASURE builds none of the image, compiler, verifier or linking mechanisms it measures. The only code it owns is the measurement command, and it hands every cause it finds to the owning lane.
- **Mechanism lanes and agents** do not run measurements and do not report coverage numbers. Their reports state what changed and which focused unit and KVM tests pass.
- **No task asks an agent for counts.** Component census, W2 transaction and per-function verifier runs are diagnostics inside the framework, not reported numbers.

## Changes

The six numbers, the denominator, the tier rules, the cause list and the command change only with the operator's approval and a dated entry in [design/changes.md](design/changes.md).
