# A generated native bridge used SIMD before kernel FPU setup

LLVM-created functions do not automatically inherit the frontend's target constraints. A generated native bridge can therefore execute unsupported instructions in early boot even when the unchanged source was compiled with the correct kernel options.

## What happened

On 2026-10-05 [6928c24a](https://github.com/eunomia-bpf/ebpfos/commit/6928c24a) preserves `target-cpu`, `target-features`, `tune-cpu`, `noimplicitfloat` and `noredzone` from the original function in generated native bindings. [The native cohort record](../history/runtime-before-end-state/NATIVE-COHORT.md#earlier-blockers-and-fixes) reports a de109 pre-init boot fault; early serial diagnosis on resume identified SIMD in generated pointer checks before kernel FPU setup. Six host tests included optimized checks without SIMD. Raw: `results/r-native-boot-20261005/`. The corrected c58 image subsequently completed a separate 1,016-root four-vCPU KVM round at 743 built, ten stock-admitted/bound/exercised functions and 977 counted compiled calls with equal BusyBox stdout. Those combined round counts are not isolated credit for this fix.

## Root cause

The new function lacked the source's native code-generation environment. Optimization was allowed to vectorize ordinary checks. This is distinct from clearing native entry instrumentation when retargeting a function to BPF: the generated native function still runs on the source architecture.

## Options and trade-offs

Disabling all optimization can hide the symptom with unnecessary performance cost. Copying every source attribute is unsafe because semantic purity promises may be false for the effectful bridge. Preserving only applicable native target/ABI constraints costs small compiler effort and retains the source execution context. Such constraints do not grant BPF pointer authority or change stock verification. Native substitution bridges are retired today, but compiled glue must likewise respect its target and context; explicit KOperation/native-oracle boundaries remain subject to their actual machine contract. No general speedup is established by eliminating a boot fault.

## Decision and rule location

The historical binding pass copied target constraints rather than source purity claims. [Design compilation and execution context](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own faithful machine behavior and honest evidence. The native bridge mechanism remains historical.

## Notice it early

Inspect attributes and native disassembly of compiler-created functions under actual Kbuild flags. Exercise the earliest reachable call, before FPU setup as applicable, rather than relying only on a userspace host test.


The [October17 formatter generator](../experiments/p-asm-files/native-formatted-lists-20261017/analysis.md) initially creates entries without the original kernel target attributes;that diagnostic link is stopped before image execution. Preserve the native attributes while clearing the obsolete parameter-relative memory summary after arguments become local/global storage. The final30 native entries contain2,533 instructions,zero SIMD operands and zero original forwarding calls;the family also checks no-FPU codegen. These are machine checks,not original scheduler execution.
