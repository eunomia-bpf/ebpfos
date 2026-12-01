# An i32 return type did not authorize a new errno path

A pointer transformation inserted a new `-EFAULT` return into functions merely because they returned a 32-bit integer. That type also represents booleans, counts, flags, enums and object identifiers; a compiler-generated error can change Linux behavior even if it makes an access easier to check.

## What happened

On 2026-09-19 [95de9362](https://github.com/eunomia-bpf/ebpfos/commit/95de936229b84e838a4e376dfec999614b2295d7) removed the fallback in `discover_arena_member_pointers`: when a typed source function had no recognized failure block, the old pass appended `ebpfos.member.pointer.invalid` returning integer -14. Discovery now skipped that relation unless both a source failure block and a source failure effect existed. The same commit removed the `bounded-i32-efault-return` and copied-aggregate arena-bound descriptions from both request consumers. This is an inspected compiler repair; the commit does not identify an executed Linux function whose result changed or a passing KVM rerun.

[5cbe164b](https://github.com/eunomia-bpf/ebpfos/commit/5cbe164babcdb00141bac914bab57b08f10308ff), one minute later, added a host source-text regression checking that member discovery required both source facts and contained neither `LLVMBuildRet` nor -14. It checked removal of this implementation shortcut, rather than executing boolean/count/error cases or proving equivalence of every remaining guard. The [successor retrospective](../history/successor-retrospective.md) records the old arena/projection route's broader limits; it is retired under today's [design](../../docs/design.md).

## Root cause

The pass treated an integer width as an error convention and supplied a failure effect absent from the source control-flow graph. Inference: a caller observing a boolean, count or identifier could receive a new value or skip required effects. The retained commits establish the synthesis mechanism, not a measured instance of each possible caller failure. [Source repair](https://github.com/eunomia-bpf/ebpfos/commit/95de936229b84e838a4e376dfec999614b2295d7).

## Options and trade-offs

Synthesizing an errno is cheap and gives an invalid-pointer branch a convenient destination, but changes the source result contract and does not supply stock object authority. Reusing an existing source failure effect avoids inventing that result; it still requires showing that the transformed condition and its cleanup match the source, at additional control-flow analysis effort. Leaving an unresolved access rejected preserves the limitation honestly while requiring more compiler work for usable coverage. None of these source-text controls measures runtime performance or demonstrates stock admission. [Repair and its narrow regression](https://github.com/eunomia-bpf/ebpfos/commit/95de936229b84e838a4e376dfec999614b2295d7), [regression](https://github.com/eunomia-bpf/ebpfos/commit/5cbe164babcdb00141bac914bab57b08f10308ff).

Today's [Compilation and Verification design](../../docs/design.md) requires faithful C++ transformations and real typed accesses, with native Linux as the separate oracle. It excludes restoring an arena tier or supplying runtime policy to make a difficult access pass. Preserving the original return and failure effects fits that design; a generic error guard based on return width does not.

## Decision and rule location

The historical fallback and its descriptive tags were removed; the arena architecture was subsequently retired. [Design P4](../../docs/design.md) owns source behavior and [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids hiding verifier limitations. **Open:** faithful compiled error and cleanup paths throughout the actual kernel closure; recognizing an existing failure effect alone did not close that obligation.

## Notice it early

Inspect every new return, failure branch and skipped effect in transformed IR. Compare the actual source API convention and caller uses, including non-errno integer results. Keep a source function with no failure block unresolved instead of manufacturing one; exercise real error and success paths before claiming equivalence. The historical [text regression](https://github.com/eunomia-bpf/ebpfos/commit/5cbe164babcdb00141bac914bab57b08f10308ff) detects this particular synthesis, but is insufficient for those semantic checks.

## Related lessons

[Source error result channels](source-error-result-channel.md), [encoded error pointers](error-pointer-sentinel-versus-live-object.md), [arena confinement](../history/lessons/arena-confinement.md), [missing producer effects](dropped-out-parameter-effects.md).
