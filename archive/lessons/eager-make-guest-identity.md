# Parsing the guest Makefile eagerly queried source Git

Eager Make expansion can execute a host-oriented Git lookup while parsing a guest’s configuration.

## What happened

On 2026-07-27 [35d24e6a](https://github.com/eunomia-bpf/ebpfos/commit/35d24e6a) replaced immediate `KERNEL_SOURCE_COMMIT := $(shell git ...)` with deferred `?=` assignment. The commit calls this a guest identity repair; its diff supplies no separate guest execution result.

The immediately preceding change, [f0e7b1d7](https://github.com/eunomia-bpf/ebpfos/commit/f0e7b1d7a9d0317a7b533b58684a4abc1b60dd19), introduced the immediate assignment inside an `origin == undefined` conditional while adding source-identity handling and shared kernel-build locks. Its timestamp is July 27 21:38:08 at UTC−07:00; [35d24e6a](https://github.com/eunomia-bpf/ebpfos/commit/35d24e6a4b451115968c5333d57ffd5c12a03969) follows at 21:39:46, or July 28 04:39:46 UTC. The complete repair changes only four lines of mk/kernel.mk. It adds no fixture, result path or guest transcript, so this source repair receives no independently observed execution credit.

The [whole top-level Makefile at 35d24e6a](https://github.com/eunomia-bpf/ebpfos/blob/35d24e6a4b451115968c5333d57ffd5c12a03969/Makefile) includes mk/kernel.mk without a host-only condition. The [whole kernel include](https://github.com/eunomia-bpf/ebpfos/blob/35d24e6a4b451115968c5333d57ffd5c12a03969/mk/kernel.mk) makes source-identity/configuration work prerequisites of kernel builds, while the [guest smoke recipe](https://github.com/eunomia-bpf/ebpfos/blob/35d24e6a4b451115968c5333d57ffd5c12a03969/mk/kvm.mk) records running-kernel facts and mounts bpffs/debugfs without using KERNEL_SOURCE_COMMIT. Inference from this dependency structure: parsing that guest target need not perform the host checkout lookup merely because its rules were included. This was a namei_ext test-kernel workflow, not today's compiled-kernel bootstrap.

## Root cause

The immediate assignment expands its shell query when the include is parsed if KERNEL_SOURCE_COMMIT is undefined. The deferred conditional assignment keeps the query text until the value is referenced. Both forms preserve an already-defined override; the repair did not newly enable that override. The unnecessary guest query follows from the source structure above, while the exact guest stderr or failing command is not retained by this patch.

## Options and trade-offs

Deferred lookup removes needless parse-time work with little effort. Explicitly carrying the real build identity is appropriate where it is needed; guessing an identity is not. Deferral is not a substitute for correct build/run attribution. Linux and stock verification remain unchanged; this supports P4/P6 measurement scope.

Deferral does not freeze the source revision once per invocation. Inference from the [revised variable and its consumers](https://github.com/eunomia-bpf/ebpfos/blob/35d24e6a4b451115968c5333d57ffd5c12a03969/mk/kernel.mk): when referenced, its recursive value can query Git again; kernel-provenance and image recipes also contain their own live Git queries. Removing an unused parse-time lookup therefore does not establish that later builds or attribution work without Git. Where the guest needs an actual captured build fact, consume that host fact explicitly; the separately observed [guest owner rejection and empty metadata](guest-git-ownership-empty-metadata.md) explains why guessing or globally disabling Git's owner check is not the repair.

Likewise, delayed lookup does not make a shared output tree immutable or hold a shell lock during Make expansion. The [shared-build lesson](shared-build-output-races.md) owns the July overlap and lock-window repairs. An explicit captured value costs orchestration care and can remain stable across the host/guest boundary; a delayed live query is simpler but can be evaluated at a different time. These are qualitative reporting/build trade-offs, not measured latency improvements. Both must preserve honest source and artifact attribution under [today's separate native oracle](../../docs/design.md), without restoring the old runner or adding unrelated admission checks.

## Decision and rule location

The historical Make variable is deferred. The unused parse-time query is repaired in source; no guest execution outcome is supplied by this commit. Current real identity reporting lives in [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Distinguish parse-time from recipe-time shell execution; inspect which target actually consumes the variable. If a later diagnostic is run, compare a guest-only target with a host build-identity target under the real guest owner, retaining any lookup error. That is a proposed early comparison derived from the source, not a test executed by this workstream.

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [workload artifact path bases](workload-artifact-path-bases.md).
