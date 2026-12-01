# A remembered MSR helper name did not match the configured header

A native instruction oracle must compile against the configured kernel’s real helper declarations; a remembered API spelling stopped the first control before execution.

## What happened

On 2026-10-10 the safe-MSR prototype first tried `rdmsrl_safe`, while the configured header exposed `rdmsrq_safe`. The first build failure is retained in `results/px3-msr-fault-status-20261010-01/`; the corrected comparison is reported in [the prototype README](../experiments/proto/archive/native-abi/msr-fault-status/README.md) and `results/px3-msr-fault-status-20261010-02/`. This lessons workstream did not rerun it.

## Root cause

The report attributes the initial build failure to a helper spelling that did not exist in the configured header.

## Options and trade-offs

Guessing a familiar spelling saves inspection but risks an unexecuted oracle. Reading the actual configured declaration is small effort and preserves the native Linux comparison. Inventing a substitute would add semantic validation work. A build failure provides no verifier or performance evidence.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures and configured compiler identity; the prototype source follows the configured Linux header.

## Notice it early

Resolve native-oracle declarations in the configured headers before constructing the control.

## Related lessons

[msr safe fault status](msr-safe-fault-status.md), [px1 module compiler](px1-module-compiler.md).

The [type-8 WRMSR step/CSV](../../experiments/p-asm-files/wrmsr-unchecked-20261012.md)
recurred on a declaration boundary: the native oracle included `linux/preempt.h`,
but `migrate_disable/enable` are declared in configured `linux/sched.h`.
The initial build failed before execution; replacing the include repaired it.
Both build logs remain in `results/p-wrmsr-unchecked-20261012.tar.gz`.
