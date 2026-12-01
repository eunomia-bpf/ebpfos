# Isolation rung: native inputs, full KVM admission and AOT comparison

## Question

Does the isolation rung preserve the preceding features and provide working cgroups and namespaces, including IPC namespaces? Does its complete corrected compiled corpus load/export in KVM, and does its linked AOT image match this native oracle?

## Setup

The earlier supplied isolation image enables several namespace choices, but its saved configuration has neither System V IPC nor POSIX message queues. Kconfig requires an IPC implementation for `IPC_NS`. The actual earlier native KVM workload stops with `namespace unavailable: ipc` after its cgroup membership check. This is a native configuration failure, not a compiler or verifier verdict.

The shared `configs/aot-isolation.config` adds cgroups and mount/UTS/IPC/network/PID/user namespace support after the existing boot, network and filesystem fragments. It explicitly supplies System V IPC for the IPC namespace dependency. The existing real Kconfig test now checks the cumulative variants and retains the requested namespace choices.

The ordinary builder reuses IMAGE's sole KBuild directory and captures Linux 7.1.8 native image, object, optimized IR and non-LTO modules together under `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched`. The retained source includes the previously recorded repairs and published dynamic native-callee storage change; it is not a clean pinned source snapshot.

The existing BusyBox and guest/workload helpers run the inherited checks, then create a cgroup v2 child, move the caller into it and back, and remove it. The namespace workload checks separate mount, UTS, IPC, network, PID and user namespace identities. In the child it checks the mapped root user and initial PID, changes its hostname, brings up a private loopback interface, and mounts private tmpfs. After the child exits, the parent hostname, network interface and mount view remain unchanged. No host namespace or cgroup is changed.

On 2026-11-03, the original Native37 image was booted again in KVM with the current rung 4 workload configuration, 2 GiB guest memory and the retained read-only block/filesystem images. The existing workload runner captured the console stream. This diagnostic supplied an empty AOT arm map to run only the native oracle; that use exposes the collector limitation recorded below.

The corrected whole-corpus run follows the two repairs qualified in [the rung 3 verified-drop report](../rung3/verified-drop/analysis.md): authoritative global-variable BTF for Source imports and the export engine, plus the published complete native-entry verifier/JIT change 953da4cd20. Native37 metadata is re-encoded without changing executable sections. Source is freshly lowered with that metadata through the existing unit compiler/cache route; it is not a backend-only replay of typeless lowered IR. Matched engine44 uses the frozen native configuration, global VAR BTF and the qualified native-entry fix. Original Native37 remains the differential oracle.

Canonical A runs the existing Source, census, pool/target binding and complete export modules. Its actual export guests use KVM, four CPUs and 8192 MiB RAM. All successful stage receipts and the final joined manifest are retained. Source0 completed earlier and was reused by the terminal A continuation; a container restart interrupted the preceding preparation attempt, whose receipt remains separate. The current A duration includes corpus preparation and the maintainer volume-throttle pauses, binding and export, and excludes the reused Source0 duration. These are execution receipts, not an unloaded rebuild benchmark. The [export memory preflight repair](export-memory/analysis.md) uses the existing helper with the maintainer’s 12 GiB minimum and was qualified by the next actual batch before publication.

After MEASURE’s standard comparison was published and checked, the existing B function test invoked normal Kbuild with --link-only and the complete export manifest. The first final link failed on native data/address references in used pools. The qualified shared ELF binding repair preserves the original native allocations and retargets function aliases with replacement; it changes no Source or BPF instructions. The production retry then linked and booted successfully. Native37 and the AOT image each run the same declared workloads in a fresh 2048 MiB KVM guest with the retained read-only block/filesystem inputs and captured virtio console.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Earlier native isolation workload | Fails because IPC namespace is unavailable | `results/rung4-isolation/before-kvm/00-native/isolation.stderr.gz` |
| Cumulative Kconfig units | Pass, including the IPC implementation dependency and preceding features | `results/rung4-isolation/focused-unit.log` |
| Matching native/source capture | Complete | `results/rung4-isolation/native-capture.log` |
| Fresh native cgroup and namespace checks | Pass; parent state is preserved | `results/rung4-isolation/native-control-kvm` |
| Inherited native BusyBox/virtio/network/filesystem checks | Both output streams match the preceding native reference | `results/rung4-isolation/native-control-kvm/comparison.csv` |
| Current Native37 BusyBox, block, network, filesystem and isolation workloads | Guest launch and every named workload return zero; stderr is empty | `results/rung4-isolation/full-source/native-oracle-kvm/00-native` |
| Current Native37 console stream | Equals `EBPFOS-VIRTIO-CONSOLE` | `results/rung4-isolation/full-source/native-oracle-kvm/00-native-chardev-rungconsole.bytes` |
| Native-only host collection | Fails after guest completion: the comparison CSV writer assumes a comparison arm | `results/rung4-isolation/full-source/native-oracle.log` |
| Corrected Source0 | Pass, exit0, 18024.095458 s; reused by the final A continuation | `results/rung4-isolation/full-source/compile-04-isolation/0-status.json` |
| Complete corpus preparation and binding | Both pass, exit0 | `results/rung4-isolation/full-source/compile-04-isolation/{1,3}-status.json` |
| Complete matched-engine KVM export | Pass, exit0, 8610.550793 s; final joined manifest published | `results/rung4-isolation/full-source/compile-04-isolation/4-status.json` |
| Complete canonical A continuation | Pass, exit0, 34707.120312 s | `results/rung4-isolation/full-source/corrected-A-acceptance.json` |
| Required pre-B per-definition comparison | MEASUREbec2cc2e8a publishes no aggregate verification drop against published rung2; checked before B | [MEASURE comparison](../../../measure/rungs/04-isolation/2026-11-04/analysis.md) |
| First full B attempt | Final link fails on pool native data/address bindings; no guest starts | `results/rung4-isolation/full-source/first-B-link-failure.json` |
| Generic pool native binding fix | Host and real KVM execution pass; no Source/export replay | [Focused report](pool-relocations/analysis.md) |
| Repaired production full-manifest AOT link | Pass, exit0, 294.139568 s | `results/rung4-isolation/full-source/link-04-isolation/0-status.json` |
| Complete paired Native37/AOT B | Pass, exit0, 308.088780 s; BusyBox, block, network, filesystems and isolation stdout/stderr match | `results/rung4-isolation/full-source/boot-04-isolation/comparison.csv` |
| Paired console streams | Both exactly `EBPFOS-VIRTIO-CONSOLE` | `results/rung4-isolation/full-source/rung4-acceptance.json` |

## Limits

The namespace checks cover the listed operations, not every namespace API or resource controller. The inherited native reference comes from the preceding configuration; the paired AOT comparison must use Native37 itself.

Complete A establishes build-time admission/export of the configured compiled corpus in actual KVM. B links the complete export manifest in place of native bodies, boots that image in KVM and establishes agreement for the declared workloads. It does not witness every function body or prove universal semantic equivalence. Trusted bodies carry no verifier safety claim. MEASURE owns the per-definition result and requested rung 2 comparison; no totals are derived from repeated export rows or the manifest here. Earlier native snapshots, Source failures and interrupted attempts retain their own scope. No preceding passing rung4 B or breaking production commit is established for the first observed link failure.

The native-only collector returned an error despite successful native guest workloads; its raw host error remains separate. The normal B configuration supplies both native and AOT arms and passes. The first full B link failure also remains separately archived. Its generic ELF binding repair preserves native allocations and compiled function entries; no function is excluded, no native fallback is added, and Source/BPF/verifier/JIT decisions remain unchanged. Completed Source IR is archived with a documented restore command in config.json before any full stage1 retry. The successful preparation/binding/export stages use retained load modules and objects, so no Source replay is needed for normal continuation.

The completed-job [retirement report](post-AB-retirement/analysis.md) records zero remaining preparation writes and retirement of consumed load IR/link outputs. The maintainer’s SIGSTOP attribution is confirmed; no IMAGE SIGCONT was sent. Emitted BPF and final images remain available; an explicit new binding run must regenerate retired load IR/providers from the retained Source and documented archive first.

## Conclusion

The common isolation fragment repairs the IPC configuration dependency, and Native37 passes cgroup, namespace, inherited workload and console controls. Fresh Source with authoritative global types and the qualified matched native-entry engine now completes canonical KVM A. MEASURE’s requested pre-B comparison is checked, and the full-manifest production AOT image boots and matches Native37 on the declared BusyBox, console, block, network, filesystem and isolation workloads. Complete rung4 A and B pass; the initial failed link and its qualified repair remain recorded.
