# Distilled module BTF had several matching base types

A module compiled successfully can still fail before its test starts when distilled BTF cannot bind a type to a unique definition in the kernel's base BTF. That load failure gives no evidence about the runtime mechanism the module was meant to exercise.

## What happened

The 2026-10-04 gate record in [e2812a88](https://github.com/eunomia-bpf/ebpfos/commit/e2812a88) retains an IRQ fixture load rejection: `bin_attribute`, size 72, matched several same-size base BTF candidates. Host build failures from GCC against a Clang kernel and a missing module linker script had first been repaired with `LLVM=1` and stock `modules_prepare`. The [whole S era record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md) explicitly leaves that IRQ admission unvalidated. Raw: `results/s-composed-perf-20261004/twentyfive-atomic-gate-runtime-supported/`.

The separately recorded 10-03 gate experiment in [83e5f698](https://github.com/eunomia-bpf/ebpfos/commit/83e5f698) also retains duplicate distilled-module-BTF failure in `results/s-composed-perf-20261003/gate-irq-lowres-diagnostic/`. Its final diagnostic image enabled high-resolution timers/unloading and disabled module debug BTF only. Kernel BTF and stock verifier limits remained intact. That image completed ten runtime checks and an IRQ stream of 376 generated/delivered, zero pending, 58 blocked, zero failures. Raw: `results/s-composed-perf-20261003/gate-sleeper-thirteen-runtime/`. This is another configuration's bounded runtime result, not repair of the ambiguous module type.

## Root cause

The raw diagnostic recorded by S identifies several base-type candidates at module BTF resolution. The record does not isolate why those definitions differed; attributing them to a particular source owner would be inference without evidence.

## Options and trade-offs

A unique faithful module/base type relationship preserves debug information and needs toolchain/BTF work. Omitting module debug BTF lets the independent diagnostic run with kernel/program BTF still enabled, but does not validate that debug configuration. Weakening stock verifier types would not address the earlier module-load stage and is excluded. Today's compiled kernel removes the native routing module under test; the infrastructure lesson still applies to separate native oracles. No product speed or source-completeness gain follows.

## Decision and rule location

The ambiguous attempt stayed failed; the supported diagnostic used a separately stated configuration. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest configuration and failure reporting; [design.md](../../docs/design.md) owns the compiled end state. Ambiguous distilled type resolution was **not demonstrated fixed**; the native gate mechanism is retired.

## Notice it early

Retain dmesg and separate module load, program admission and fixture execution. Check compiler/module preparation and base-BTF resolution before assigning an IRQ test's failure or success to its gate logic.

The [October27 V journal epochs/CSVs](../../experiments/v-linking/journal-epoch-20261027/analysis.md) repeat this before any migration: distilled `attribute_group` finds two same-sized base candidates and the module load returns -22. Rebuilding the test module through stock Kbuild without `--distill_base` retains full split BTF IDs against the exact executed image; all BTF remains enabled and validated. The existing machine checker confirms all 3,529 instruction bytes and allocated data are unchanged. The module then passes 112 assertions and five lifetime controls, including stock-loaded BPF switch checks; the separate native oracle retains its portable distilled metadata. This avoids lossy relocation for this exact base and does not fix portable cross-kernel distilled matching or grant authority from a name/size match. The L2 native-symbol fixture repeats this with `address_space` in `results/v-l2-bindings/guest`: forcing an ordinary full split module against the exact executed image preserves type validation. Its later current-kernel run is retained in `results/v-l2-bindings/guest04-current`; this is an exact-base fixture repair, not portable distilled-BTF resolution.

F7's first L6 owner used its compiled `.BTF_ids` value directly as a live
module type ID. The immutable table maps used the relocated live ID, so rule
lookup missed the map and called the original method; the old method's
wider output exposed the mismatch. Resolving the compiled ID once with
`btf_module_type_id(THIS_MODULE, id)` restores the table lookup. That helper
is declared by `linux/bpf_operations.h`, not `linux/btf.h`. The initial miss
is retained in `results/formal-f7/kvm-2`; the completed test uses actual
shared inode/socket state across L6, L7 and L8. The separate stale-build
retry is recorded in the measurement-identity lesson.
