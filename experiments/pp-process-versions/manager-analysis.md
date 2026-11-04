# Verified runtime publication of process views

A verified eBPF runtime now prepares and publishes process function tables.
The compiled arm uses that path for all eight successful policy tables,
including tables held only by mappings and tables used after producer and
consumer modules unload and reload. Two BusyBox process groups still run
opposite policies concurrently, share memory objects, and evolve independently.
The policy-call path is unchanged.

Raw: `results/pp-verified-views-20261016-01/` through `-04/`.
[Publication counts](../../archive/experiments/pp-process-versions/manager-data/publication.csv),
[every runtime request](../../archive/experiments/pp-process-versions/manager-data/requests.csv),
[context/size controls](../../archive/experiments/pp-process-versions/manager-data/manager-controls.csv),
[attempts](../../archive/experiments/pp-process-versions/manager-data/attempts.csv). Reproduce the final pair with `run.py
--process-views --separate-consumer --shared-objects --ownership
--verified-manager --reuse-objects results/pp-process-versions-20261016-13
--work SMALL_BUILD --out NEW_RAW`; extract with `manager_report.py`.

Kernel7b9c719d8 exposes one generic, sleepable syscall-only service:
`bpf_ebpfos_function_view_open_pure(sources, sources__sz, generation,
program_type)`. It requires CAP_SYS_ADMIN, snapshots the complete source
array, and uses the existing typed binding and complete-before-publish
implementation. It accepts program descriptors and native/compiled BTF IDs,
not executable addresses. Program type, independently verified globals,
prototype/layout compatibility and bare-call context remain checked before
publication. Nothing relaxes the verifier or changes its limits. The
[native-interface choice](../../docs/native-set.md) records why stock BPF
commands and close do not supply typed-table preparation.

`view_manager.bpf.c` uses a normal array map and the service. Its two-record
capacity is diagnostic; the service has no such fixed component limit.
Eighteen fresh manager loads each process21 instructions under the unchanged
1,000,000 limit. Eight requests publish tables and ten refuse. The host uses
libbpf's C API to transport requests, then closes each manager immediately;
only ordinary table/object references retain the policy graphs. The runtime
runs during preparation, never from a policy call.

The final compiled guest passes370 independent evolution/rollback checks,
260 shared-object checks, eight preceding cold refusals and four ownership
controls, with separate native agreement
([outcomes](../../archive/experiments/pp-process-versions/manager-data/outcomes.csv), [phases](../../archive/experiments/pp-process-versions/manager-data/phases.csv),
[sharing](../../archive/experiments/pp-process-versions/manager-data/sharing.csv), [ownership](../../archive/experiments/pp-process-versions/manager-data/ownership.csv)).
The partial two-member preparation now runs through the verified manager:
its later invalid member refuses and the first program retires. The old
response-copy EFAULT test remains on the diagnostic ioctl interface, as does
its two-version label restriction; these are not attributed to the generic
service. A missing native type now reports the generic service's EINVAL
rather than the fixture's EPROTOTYPE. No refusal is suppressed.

Both manager-created policy tables survive physical producer/consumer unload
and reload. The common owner stays pinned, new consumers use the old tables,
and closing their last owners retires both graphs
([reload checks](../../archive/experiments/pp-process-versions/manager-data/boundaries.csv),
[mapping-only lifetime](../../archive/experiments/pp-process-versions/manager-data/shared-lifetime.csv)). New controls
refuse raw-tracepoint admission, an actually non-sleepable syscall program,
empty/partial source arrays, an oversized manager request and a mismatched
program type. Oversize refuses in the verified manager's memory-bound check;
the other three request errors reach the service. No admission-refused program is executed.

Attempt01 completes the original workload before the extra controls exist.
Attempt02 repeats that success but fails its new non-sleepable expectation:
libbpf adds sleepability after the public flags setter, so the submitted
program correctly admits. The diagnostic now clears the actual load options
in a prepare callback. Attempt03 stops on a C++ enum conversion during host
build. Attempt04 passes all controls. The original verifier logs and failures
remain; none is presented as a compiler or kernel repair.

Callback batch medians are9.111ns/call compiled and9.180ns native for both
versions ([costs](../../archive/experiments/pp-process-versions/manager-data/costs.csv)). There are1,024 windows of1,024
calls per version; the largest compiled window averages94.62ns/call. Table
lookup is outside the bracket. These are one-copy batch averages, not
single-call tails or evidence of a speedup. The existing VMA operation slot
still calls the selected verified global with zero added version-selection
instructions. [Full syscall costs](../../archive/experiments/pp-process-versions/manager-data/operation-costs.csv) and
[individual samples](../../archive/experiments/pp-process-versions/manager-data/operations.csv) remain; cold manager load
and publication latency are unmeasured.

Clang18.1.3 compiles the runtime. The original Linux policy objects, matching
b809 headers, Linux7.1.8 #63 GCC13.3 image and stock verifier limits are
unchanged. The new kernel C executes in the common-owner test module and also
compiles as built-in code ([host-only check](../../archive/experiments/pp-process-versions/manager-data/builtin.csv)); a
rebuilt image with that built-in service has not been executed. No whole-image
batch runs. This gives RT a verified publication path over its common pure
function contract. Integration into RT's multi-entry controller, ordinary
anonymous mappings and general process-specific direct kernel calls remain
open; the executed policies still govern diagnostic memory objects.

After evidence commit1a3d9404c is pushed, retire the completed build tree: 385273856 allocated bytes ([receipt](../../archive/experiments/pp-process-versions/manager-data/retirement.csv)). No live command, working directory or open file uses it. Compressed raw attempts and borrowed inputs remain; zero PP build trees remain.
