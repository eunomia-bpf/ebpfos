# A generated BTF header was included twice

The BTF declaration generator emitted a complete C header without an include
guard. A component included it directly, then included a layout header that
also needed those declarations. The same generated record and offset enums
were defined twice, stopping host preparation before KVM.

The [exec-container migration analysis](../archive/experiments/rt-component-runtime/binprm-layout-analysis.md)
retains `results/rt-binprm-layout-20261014-01/failure.log.gz` and the exact
`binprm_types.h.gz`. Clang reports record and enumerator redefinitions and
identifies both include sites. This is repeated inclusion of one generated
header, distinct from mixed archived/live versions or missing dependencies.
No guest or stock verifier ran in that attempt.

The shared C++ `write_contract.cpp` now emits `#pragma once` before the actual
libbpf-generated declarations. Both the component and layout header can keep
their real dependencies. Python does not alter generated types or header
text. Later builds reach the separately recorded pointer-ABI and C++ tag
failures; completed native/eBPF pairs then exercise the migration. Header
compilation alone establishes no admission or migration preservation.

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns accurate execution scope and
[Design Compilation](../../docs/design.md) owns C++/libbpf product generation. No new
workflow gate is needed: compile the generated header through its actual
consumer include graph and retain the original diagnostic. Keeping one
include out of a consumer would hide the generator's reusability defect.
