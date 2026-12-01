# Host headers hid the selected kernel API

A host tool can compile against a recent libbpf header while accidentally taking an older system Linux UAPI header. Its build failure then says nothing about the selected guest kernel or the compiler’s emitted programs.

## What happened

On October 5 the registration generator stopped building after libbpf added `struct bpf_ebpfos_field_access`: its `<linux/bpf.h>` came from the older host installation. Putting the pinned kernel’s tool UAPI headers first repaired the generator. Against the f696333e3 input it reported 1,363 native candidates, 18 selected and 45 capacity-deferred; none of 165 first native-permission failures was eligible or merely capacity-deferred. Raw: `results/u-audit-20261005/`. The repair changed zero compiled, admitted or composed counts. [October 5 audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/IMPORT-WALL-20261005.md), [a90d276f](https://github.com/eunomia-bpf/ebpfos/commit/a90d276f).

The October 11 [PTE store fixture](../../experiments/proto/archive/native-abi/pte-preserve-jit/analysis.md)
also exposes a linked-library mismatch. The current tool headers declare the
field-access setter, but the older canonical libbpf archive lacks its symbol
(attempt 03, no guest). A callback through that cached library route then
reaches the verifier without the requested authority (attempt 05, fourteen
processed instructions, `field authority missing`). The supported setter and
existing U-built libbpf archive admit the unchanged body in attempt 06; later
harness repairs lead to execution in attempt 09. This comparison changes both
the loading route and library, so it does not isolate a particular internal
ABI member as the cause. Raw `results/proto-pte-preserve-jit-20261011-{03..09}/`
retains actual commands and failures. Selecting headers alone is insufficient;
the linked implementation must support the interface being used.

## Root cause

The [October 14 combined native-binding/typed-caller pair](../archive/experiments/u-imports/bound-native-callers-20261014/analysis.md)
repeats the linked implementation failure. The complete eleven-root pair loads
two original futex bodies with WK's loader, but the standalone executor links
the older stock archive and rejects their exact field writes. Replacing only
the reader objects still rejects. Linking the same frozen readers against the
matching L1 archive admits the unchanged object/table and completes 2,048
exec-cleanup records matching separate native Linux. Both failed execution
loads remain compressed under `results/u-bound-native-callers-20261014/`;
neither executed a rejected body. Headers and a successful callback alone do
not establish that the linked library transmits the requested load options.

Header search order combined two incompatible API revisions. This was a host build failure, not a stock-verifier rejection or evidence that field permissions were sufficient. [October 5 audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/IMPORT-WALL-20261005.md), [a90d276f](https://github.com/eunomia-bpf/ebpfos/commit/a90d276f).

## Options and trade-offs

Using host defaults reduces setup effort but loses the actual API identity. Selecting the input kernel’s tool UAPI headers repairs the observed mismatch with little orchestration work. Changing the kernel interface to match the host is larger work and changes the experiment. Rebuilding unchanged guest objects supplies no benefit. No Linux semantics, stock-verifier acceptance or runtime performance changed; native registration itself is retired in today’s design. [October 5 audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/IMPORT-WALL-20261005.md), [a90d276f](https://github.com/eunomia-bpf/ebpfos/commit/a90d276f).

## Decision and rule location

The historical build script selected pinned tool UAPI headers. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest tool identities; [design compilation](../../docs/design.md) requires actual compiled closure, rather than native permission expansion. The build defect is fixed in its historical scope. [October 5 audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/IMPORT-WALL-20261005.md), [a90d276f](https://github.com/eunomia-bpf/ebpfos/commit/a90d276f).

## Notice it early

For an unknown API struct, inspect the compiler’s include search and resolved header before diagnosing the kernel. Keep the build error and identify the headers actually used. [October 5 audit](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/IMPORT-WALL-20261005.md), [a90d276f](https://github.com/eunomia-bpf/ebpfos/commit/a90d276f).

## Raw capability UAPI retains a sparse annotation, 2026-10-16

The [PP delegated-view pair/CSVs](../archive/experiments/pp-process-versions/delegated-analysis.md)
first stops building its C++ supervisor because raw `linux/capability.h`
contains `__user`, unlike the installed userspace header used by the C worker.
The actual compiler stream is retained in
`results/pp-delegated-20261016-01/`; no guest starts there. A local annotation
shim lets the intermediate pair build. The final implementation moves the
courier into a standalone C program and keeps credential inspection in C
with installed userspace headers, removing the mixed C++ include and shim.
No kernel or verifier annotation changes. The final separate native/compiled
KVM pair validates real/effective/saved UID/GID1000 and empty capability/group sets.
The host-header build failure was neither a verifier refusal nor a credential
permission failure; actual permission checks are exercised separately.

## Pytest and lit fixture recurrence, 2026-10-27

ORGT's shared fixture first selected stale kernel-tools BPF UAPI declarations:
libbpf then failed on `BPF_MAP_TYPE_OPERATIONS`. Adding the raw kernel UAPI
header exposed kernel annotations instead. The fixture now exports the selected
`kernel/include/uapi/linux/bpf.h` with the kernel's own `headers_install.sh`
before compiling libbpf. Both failed setup logs remain in `/var/tmp/orgt/`.
These are host build failures, with no verifier or execution result.
