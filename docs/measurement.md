# Measurement

All coverage numbers come from one framework, one command and one measurement agent (maintainer, 2026-10-29).

## The six numbers

Each measurement reports exactly these six numbers, for one kernel commit and configuration:

1. **Definitions.** The C function definitions in the configured image: the ELF function symbols that come from C source. Functions written in assembly source files and compiler-generated aliases are excluded. This is the denominator. Each rung of the configuration ladder (A3d) has its own denominator, and each rung is reported separately.
2. **Compiled.** Definitions the compiler emits as eBPF.
3. **Running as eBPF from boot.** Definitions whose eBPF body runs in the booted AOT image, verified or trusted. This counts only when the image boots in KVM and its BusyBox and evaluation outputs match native Linux. The runtime path is reported beside it: definitions whose eBPF body runs after the same compiled bodies are loaded into the booted native kernel of that configuration through the verifier-first transaction and linked in place, with the same output comparison.
4. **Verified.** Definitions whose program the upstream verifier accepted: before boot, the compiled definitions it accepts at build time; after boot, the running subset.
5. **Live-replaceable.** Running definitions that can be replaced at run time through the entry-replacement link or the per-view kernel mapping (linking.md), reported for the AOT path and the runtime path.
6. **Native.** Definitions that keep their native body. Each carries one cause from the shared cause list.

The trusted count is number 3 minus its verified part. The per-definition rows, with tier and cause, are published with the numbers.

## Stages

Each number is reported as soon as its stage finishes for a configuration (maintainer, 2026-10-30). After compilation and build-time verification: definitions, compiled, accepted by the upstream verifier, and native with causes. After the image boots and matches native: running and live-replaceable, for the AOT path, and for the runtime path (maintainer decision (2026-10-30)). All ladder rungs run compilation and build-time verification now; boot comparisons proceed rung by rung.

## Who runs it and when

- **The command** is `python3 -m tools.eval measure`. It builds the AOT image, boots it, runs the runtime path on the booted native kernel, compares the outputs and writes `experiments/measure/<YYYY-MM-DD>.csv` with the six numbers and the per-definition rows.
- **The MEASURE agent runs it**, whenever a stage finishes for any rung. MEASURE builds none of the image, compiler, verifier or linking mechanisms it measures. The only code it owns is the measurement command, and it hands every cause it finds to the owning workstream.
- **Mechanism workstreams and agents** do not run measurements and do not report coverage numbers. Their reports state what changed and which focused unit and KVM tests pass.
- **No task asks an agent for counts.** Component census and per-function verifier runs are diagnostics inside the framework, not reported numbers. The W2 transaction is the runtime path's running stage and is reported only through the measurement command.

## Changes

The six numbers, the denominator, the tier rules, the cause list and the command change only with the maintainer's approval and a dated entry in [design/changes.md](design/changes.md).
