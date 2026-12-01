# AOT BPF workload acceptance

## Question

Can the BPF rung reuse the existing functional controller and the preceding matching kernel capture, while retaining real program execution and unsafe-program rejection checks?

## Setup

The boot configuration already enables BPF for the build-time verifier and JIT. The matching cumulative isolation capture at `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched` therefore supplies this workload as well. This adds a functional workload, not a distinct kernel configuration or a second native build. Its Linux 7.1.8 retained source includes the repairs recorded in the preceding rung report; it is not a clean pinned source snapshot.

The existing `runtime/measure/native_subsystems.c` already implements map operations, scalar program loading and execution, JIT information, and program accesses to map values. Its new `bpf` selector runs those existing groups. The default full controller still exercises its other BPF groups. The focused kernel test now builds this same controller instead of carrying another implementation of a scalar BPF program. It preserves the original constant return value and uninitialized input-register rejection, alongside the shared controller's uninitialized return rejection and unsafe map-access checks.

The common userspace controller builds statically with strict warnings and installed public Linux headers. Using the raw kernel UAPI directory failed because the broader controller's futex header also requires kernel compiler headers. The strict build separately exposed an existing signed comparison in the Unix descriptor-transfer workload; the comparison now uses its actual iovec length. The failed compiler diagnostics remain under `results/rung5-bpf/focused-unit-*.log`.

The host unit denies the BPF syscall at a test-only link boundary and checks that the controller preserves the syscall failure. It simulates no verifier and makes no kernel execution claim. The guest test builds the ordinary controller, runs real kernel map/program operations and Unix descriptor transfer, and saves the upstream verifier logs. Repeated separate native KVM boots run the full preceding BusyBox, virtio, network, filesystem and isolation workloads before the BPF workload. Stable workload output and stderr are retained separately from verifier diagnostic logs.

The first full-prefix native comparison exposed nondeterministic BusyBox `Terminated` diagnostics when waiting for deliberately stopped network servers. The older saved reference also contained those diagnostics, so comparing the repaired run against it correctly failed. Those raw attempts remain in `results/rung5-bpf/native-control-kvm` and `native-control-fixed-kvm`. Every network-rung workload now redirects only its expected server-reaping diagnostics at the `wait` command. Actual server and workload stderr remain separate and compared. The corrected workload is rerun on separate native boots instead of normalizing the saved output.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Shared-controller strict build and host syscall-error unit | Pass | `results/rung5-bpf/focused-unit-preserved.log` |
| Focused shared BPF and Unix descriptor KVM test | Pass | `results/rung5-bpf/shared-controls-final-kvm` |
| Real scalar and map-backed program execution | Pass; returned values and map effects checked, JIT code present | `results/rung5-bpf/native-paired-kvm` |
| Unsafe program controls | Upstream verifier rejects uninitialized input/return and unsafe map access | `results/rung5-bpf/native-paired-kvm/*/native-bpf-*.log.gz` |
| Network cleanup on earlier corrected and matching network captures | Both streams agree in native KVM | `results/rung5-bpf/network-cleanup-paired-kvm` |
| Inherited native workloads | Both streams match on separate boots of the preceding matching native image | `results/rung5-bpf/native-paired-kvm/comparison.csv` |
| Complete compiled-body A5 | Pass by identical shared IMAGE A4; no separate A5 run | `results/rung5-bpf/full-source/shared-A-adoption.json` |
| Canonical paired AOT B5 | Pass; Native37/AOT46, exit0/24.041252s; cumulative workload and BPF controls match | `results/rung5-bpf/full-source/rung5-acceptance.json` |

## Limits

The initial checks were native functional controls. The completed canonical B5 now establishes matched Native37/AOT46 execution of the cumulative workload and BPF controls. It does not establish complete BPF API behavior. The BPF-enabled configuration is the preceding isolation configuration, so no distinct configuration result or causal coverage delta is claimed. Additional perf and map-variant groups remain in the existing full controller; they are outside this deterministic boot comparison.

The complete source compilation and matched KVM export for this configuration passed in IMAGE rung4. A5 adopts that actual A4 receipt because all producer inputs and the image are identical. B5 separately boots the native oracle and AOT image with the added BPF workload. No measurement command or duplicate compilation pipeline was added.

## Conclusion

The feature workload uses one shared BPF implementation and the already BPF-enabled matching native capture. Real KVM controls preserve program execution, map effects, JIT emission, verifier failures and the preceding native workload behavior. Compiled-body A passes through the identical shared A4 producer, and canonical AOT boot check B5 passes.

RUNG2 takes rung5 after the complete rung3 Native36/AOT50 A/B pass.
IMAGE commits213b544594/cabc44d1c0/ebcd4cd388 already start rung4
Source and matched-export preparation, so its ownership is preserved.
The actual native image/object, source IR/modules and resolved config
paths for rung4 and rung5 are identical. That config already enables
BPF syscall/JIT plus the preceding isolation features. The common
compiled-body A is still pending with IMAGE's same-configuration
producer; no second Source or kernel build is started.

The stale rung5 scratch census/compiler metadata now references IMAGE's
current durable producer. The existing canonical B function is prepared
as full-source/B-command.json with the full cumulative workload plus
the retained shared BPF probe. It consumes the rung4 AOT image without
rebuilding IMAGE's kernel. Only guest scratch uses a rung5 subdirectory
of RUNG2's existing build. The shared full manifest, A receipt and AOT
image are absent at preparation, so no A5/B5 verdict is claimed.
full-source/shared-inputs.json records the actual dependency and recipe
validation. Prior native-only controls remain historical evidence.
No owned output is retired; reclaimed bytes0.
Continuation observed 2026-11-04: the retained rung3 Native36/AOT50 full
A/B receipts remain passing, and c940c6ae55 records the separate focused
verification repair. IMAGE owns rung4 and its corrected Native37 producer,
which also supplies rung5. A single dependency check ran from00:57:45
to01:27:45 UTC (1800 seconds); the observer reconnected using its original
deadline. The original Source command completed0, and corrected native-BTF
encoding completed0. Neither is a full compiled-body KVM A verdict.
The corrected full manifest, shared A receipt and AOT image were still
absent at the deadline. Available memory was below12GiB during the next
heavy-phase checks. No new A5/B5 acceptance is claimed, and the prepared
canonical B command remains ready for the shared image.

The earlier native-control output is preserved in results/rung5-bpf.tar.gz.
Reading its comparison CSVs confirms the recorded matching cumulative
workloads including BPF; this is historical evidence, not a new guest run.
Raw full-source/native-reference-archive.json records that archive read.
Raw full-source/shared-producer-wait-20261104T0050.json retains the timed
dependency check, Source/BTF receipts and resource observations. No new
Source, kernel build or scratch was started; reclaimed bytes this turn0.

The corrected IMAGE rung4 producer is now complete. Native image/object, source IR/modules, Kconfig, compiler, census, full export and AOT image are the exact same inputs named by rung5. CONFIG_BPF, CONFIG_BPF_SYSCALL and CONFIG_BPF_JIT are already enabled in this shared configuration. Therefore compiled-body check A5 reuses the actual complete A4 receipt (exit0/34707.120312s, with full matched export0/8610.550793s); no second compile/export is run. IMAGE B4 also passes0/308.088780s, which establishes the common isolation workload only. The additional BPF workload still needs its own B5 execution. At that observation the existing B-command.json had no image builder and was ready on the corrected image; B5 was deferred behind the corrected rung3 replay. Raw full-source/shared-A-adoption.json records exact input identities and receipts.

On 2026-11-04 the maintainer prioritized rung5 ahead of the independently running corrected rung3 replay. The unchanged canonical B command completed successfully in 24.041252 seconds. Real KVM boots used Native37 and AOT46 with 2048 MiB each. BusyBox, virtio/block, TCP/Unix, ext4/overlay/proc/sysfs, cgroups/namespaces, BPF and console bytes match. BPF stdout and empty stderr agree; the verifier logs retain rejection of uninitialized return/input and nullable/out-of-bounds map access. The result retains the existing configuration and shared full export; no Source, kernel rebuild or second export was started. Raw full-source/rung5-acceptance.json links the commands, comparison, outputs and verifier logs. MEASURE can reuse the shared manifest named in config.json; its published numbers were not edited.

The operator requested a fresh B5 after cancelling the corrected rung3 replay. The unchanged canonical workload passed again on Native37/AOT46 in 15.935411 seconds, using the corrected rung4 image and 2048 MiB KVM guests. All cumulative workloads, BPF stdout/stderr and console bytes match. Raw results/rung5-bpf/full-source/recheck-20261104T194933Z/B-validation.json retains this separate execution; no compiler, export, kernel build or measurement was run.
