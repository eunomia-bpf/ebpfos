# Available dependencies were incompatible with the historical workload

A package name or successful configure step does not establish that old workload code, generated bindings and runtime libraries use compatible APIs and ABIs.

## What happened

June 30–July 2 external workload builds mixed incompatible Thrift, C++ library, MPI, plotting and client APIs; some adapted subsets passed while the full original workloads remained unclosed. The [published dependency record](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/archive/lessons/third-party-dependency-abi-drift.md) retains the source reports and raw paths. Those workload details are now covered by [historical workload reproduction](historical-workload-oracles.md); this lesson retains the directly relevant shared compiler-loader/libbpf failures below.

On 2026-10-04, the pinned-provider archive's `candidate-p317` stopped before compiling its whole inventory: a `cd66fbfe` driver passed `--provider-targets` and its path to a `317f5867` splitter that rejected both. The [complete retained attempt diagnostic](../history/data/m2-u-provider-pinned-20261004.tar.gz.attempts.csv) preserves the command-line errors, including the suggested `--provider-coverage` spelling; that suggestion does not establish equivalent semantics. Raw: `results/m2-u-provider-pinned-20261004.tar.gz`, member `m2-u-provider-pinned-20261004/candidate-p317/inventory.log`. The [recovery analysis](../history/data/m2-u-provider-pinned-20261004.tar.gz.md) keeps the later completed `cd66fbfe` candidate and BTF retry separate. The [317f5867 compiler commit](https://github.com/eunomia-bpf/ebpfos/commit/317f586783a942f06dd0f274088a435805aa7c73) and [cd66fbfe provider-target change](https://github.com/eunomia-bpf/ebpfos/commit/cd66fbfe2fbcd10ce2ad6ec46b8b43431188e0ab) date the differing source interfaces, not the individual attempts. Matching compiler and driver fixes this setup boundary with orchestration effort and no change to Linux semantics, verifier limits or runtime cost. Porting the driver to an older interface requires checking the actual target-selection behavior; merely dropping or renaming the option can change the compiler input and invalidate a comparison. This is the same incompatible-consumer problem as the frozen-library cases below, distinct from the [assembly conversion exception](provider-retries-stopped-before-stock-load.md). The historical matched candidate completed; generic interface compatibility remains a setup obligation, and this failed attempt supplies neither an admission loss nor a performance measurement.

On 2026-10-05 the [V field-recovery census](https://github.com/eunomia-bpf/ebpfos/blob/8bcda900/experiments/v-verifier/TYPE-FIELD-RECOVERY.md) encountered six pre-boot link failures after another lane changed the shared loader to call an API absent from its frozen libbpf. Replaying those batches with the original harness/loader source snapshot completed all 892 loads and reproduced 222 admissions. The failed link attempts are retained separately under `full-load/preboot-failures/` in `results/v-type-flow-20261005.tar.gz`; none is a verifier rejection. Inference: freezing the library without its consumer left the dependency interface unfrozen. Snapshot the small consumer source and compatible library together, retaining canonical images in place; compatibility isolation is orchestration effort, with no Linux semantic or runtime performance change.

The same boundary failed twice more on 2026-10-06. The [scalar-write pilot report at 5b940a3c](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c/experiments/m2-busybox-set/WRITE-PILOTS.md) records a field-declaration setter absent from the canonical libbpf archive. Building libbpf from the same pinned kernel source supplied that existing API; the image already implemented it. The loader returned `EOPNOTSUPP` when declarations were requested without the API, while an old-library guest still reached both no-grant store rejections. Final paired guests retained the same permissions and source bodies: exact 8-byte grants admitted both writers; absent or wrong-width grants admitted neither. Raw: `results/m2-write-pilots-20261006.tar.gz`. The [source-return report at 661439bd](https://github.com/eunomia-bpf/ebpfos/blob/661439bd/experiments/v-verifier/SOURCE-RETURN-CONTAINER-PILOTS.md) separately retains a pre-boot link failure when concurrent M2 edits made the shared C loader call that API against an older pinned archive. A private small snapshot of the committed `e7a2882a` consumer repaired the link without staging M2's edits. Raw: `results/v-source-return-containers-2d3e88d-20261006.tar.gz`. Matching the consumer to its library and rebuilding the library for an intentionally used API were two different repairs to the same interface mismatch; neither supplies permission, pointer trust or closure-complete credit. Native caller substitution is retired in today's [design](../../docs/design.md).

The October 12 [WK queued-guest archive repair/CSV](../history/wk-runs/wk-native-guest-archive-20261012.md) catches a related preparation mismatch before switching guests. SC's native-set image keeps its matching libbpf under `image/tools/bpf/resolve_btfids/libbpf/`; WK's default sibling `source/tools/lib/bpf/libbpf.a` is absent. Forward the explicitly selected archive with the queued image/native list through the existing override. Ten host controls preserve the completed audit, configuration, workers and missing-input request. This is host handoff evidence, with no new KVM run or admission claim; canonical inputs remain in place.

The [scoped native-guest repair/CSV](../history/wk-runs/wk-hub-native-context-20261012.md)
repeats this when the separate hub watcher adopts that prepared guest without
the full controller's environment override. Three checks stop on the absent
sibling archive, before a verifier verdict. Selecting the existing image's
matching archive repairs this consumer; an explicit missing override still
fails. The scoped handoff also retains the frozen native list and actual import
metadata rather than trying to compile native declarations as eBPF bodies.
Twenty-five host controls and the six-entry prepared inventory readback pass;
caller prototype checks and whole-image effects remain pending. A successful
handoff in one controller does not propagate its environment to another.

The [fresh native rerun library repair/CSV](../history/wk-runs/wk-native-rerun-library-20261012.md)
closes the same path mismatch in the full CLI: the generated command preserves
image/list arguments but cannot inherit a prior controller's archive override.
When the sibling source archive is absent, select the existing image archive;
preserve explicit overrides and existing source/stock layouts. Eighteen host
controls and actual-library readback match the verified `7adc6c16ff9f` handoff.
This is library selection, not a new compiler/KVM admission or a replay of the
earlier frozen compiler snapshot.

The [merged twenty-import handoff/CSV](../history/wk-runs/wk-merged-container-handoff-20261013.md)
first stops before queue mutation because `btftool` is absent from PATH.
The repository's existing BTF FUNC reader supplies the actual twenty-name
readback without building or substituting a compiler tool. The selected image's
library differs from the earlier archive, so its explicit matching archive
travels with the queued image/list. The preserved host failure is neither a
compiler refusal nor a verifier rejection; the active full wave continues.

## Root cause

The selected packages changed interface generations or mixed independently installed library sets. The October 4 driver and splitter similarly came from revisions exposing different command-line interfaces, as their retained error shows. The report distinguishes the systemic Thrift port from a missing-header fix.

## Options and trade-offs

A compatible historical toolchain reduces source changes but costs maintenance and reproducible setup effort. A declared port can restore functionality at substantial effort and needs new oracle results. Substituting another implementation is easier but changes the measured system. Isolating the actual matching library set repairs loader selection without inventing an ABI. These userspace failures are not stock verifier rejections; current Linux-source compilation and its native oracle must preserve their own configured source/toolchain identities. No benchmark performance claim survived these build failures.

## Decision and rule location

The report retained compatibility flags and limited each reproduction claim; the original full IndexFS RPC workload was not credited. [Design P4/Measurement](../../docs/design.md) and [AGENTS.md real identities and raw failures](../../AGENTS.md) own this scope. These retired workload dependencies are not blockers for the current compiler.

## Notice it early

Read the first actual compiler/linker error and inspect the libraries the executable resolves. Check generated pointer types and runtime library families before treating another missing-header shim as a completed port. For an unknown splitter option, inspect the selected driver and compiler interfaces before treating the stopped inventory as complete. For an undefined libbpf symbol, check both the consumer snapshot and the actual archive’s exported API; a current header alone does not supply the symbol, as the October 6 reports show.


The [accounting agent preparation/CSV](../../experiments/eval/accounting-agent-loop/analysis.md) retains a host-only missing-link dependency. Its unchanged C++ recognizer includes an archived program under a renamed main;the external earlier_link_main remains emitted and references btf__parse/libbpf_get_error/btf__find_by_name_kind/btf__free,even though the experiment never calls that function. Add the captured matching libbpf archive and its elf/z/zstd dependencies to this host tool's link;do not substitute BTF functions or alter the recognizer. The failed/fixed argv,exit status and stderr are compressed in results/wk-accounting-agent-20261018T013832Z/{initial-composer-build,composer-build}.json.gz. No KVM call or verdict is attributed to this link repair.

The October 24 [V link replay and CSV](../../experiments/v-verifier/LINK-REFUSALS-20261024/toolchain.md) repeats the field-options mismatch: a stock loader linked against canonical libbpf rejects 63 component-authority preparations with EOPNOTSUPP before verification; the same loader source linked with the matching field-aware archive completes 36 source graphs. A retired register-entry symlink then becomes 36 identical emit failures. The common preflight now checks that configured executable before dispatch, preserving the single toolchain error. Four host controls and both failed/corrected raw runs remain under `results/v-link-refusals-20261024/`; no rejected proof, new link or call price is inferred from either setup failure.
