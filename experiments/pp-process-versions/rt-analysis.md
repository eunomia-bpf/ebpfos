# RT manager adoption of per-process views, 2026-10-16

RT's compiled C manager now optionally contains both its existing entry linker
and the process-view publisher. The common C ABI and libbpf C client live in
`experiments/rt-live/function_views*`; PP's standalone manager includes the same
publisher. Build RT with `entry_build.py --process-views` to enable it. The
default entry program remains byte-identical: 1,104 bytes / 138 instructions.
This opt-in leaves existing images usable without the new view service.
The independent-object variant also host-compiles with process views enabled
at capacity 230; [build scopes](../../archive/experiments/pp-process-versions/rt-data/manager-builds.csv) distinguish that
check from the single-entry pair-manager KVM execution here.

Two separate four-CPU, 2-GB KVM guests run native and compiled memory-policy
arms on the same focused Linux image. Each arm passes 370 process evolution /
rollback checks and 260 shared-object checks. Two BusyBox process groups select
different immutable tables at process creation, evolve independently through
five phases, and retain the original policy on older objects. Both groups map
the same underlying pages, observe each other's writes, and inherit the same
device file. The check covers 49,152 alias bytes / 24,576 unique bytes. Mapping
owners keep the compiled graphs alive after table/source handles close; the
graphs disappear after the last child mapping closes.

In the compiled guest the actual RT entry manager simultaneously links the
original Linux `special_mapping_split` entry to a verified global function.
Readback of the entry's first 16 bytes resolves its direct jump to the first
global's exported JIT address, before and after process evolution. RT then
switches to a second independently verified copy; its jump remains intact
through shared-object operations. Restore reproduces the original 16 bytes,
and close succeeds. Ordinary VVAR interior `mprotect` calls return the expected
EINVAL before and after the workload. These are entry-byte and syscall-result
checks, not dynamic hit counts. The two RT copies implement the same original
denial policy; the differing per-process policies apply to the diagnostic's
owned memory objects. RT's older entry protocol retains those two entry graphs;
only the separate object-view graphs have demonstrated physical retirement.

The combined manager's entry root verifies at 176 processed instructions and
its publisher at 21, each with one function. The same loaded publisher handles
all nine requests while its entry-control sibling keeps the real entry active:
four tables publish and five requests refuse. Three other cold descriptor/version
refusals complete the process controller's eight controls. Policy graphs have
two functions and process 6/8 instructions. Publication still uses kernel
`7b9c719d8`'s snapshot/prepare/publish service and the existing checked RT pure
function lease. No checks or budgets change.

Per-call compiled batch medians are **2.158 ns deny / 2.754 ns allow**; native
medians are **1.836 / 2.730 ns**. Each value summarizes 1,024 windows of 1,024
calls, callback plus loop, with table resolution outside the TSC bracket.
Reported p99/max values describe window averages, not individual-call tails.
Binding copies the selected pointer into the ordinary memory object's
`vm_operations_struct.may_split` slot at object creation. Linux's existing
`__split_vma` caller uses that slot; there is no additional version selection
instruction per call. This structural statement is narrower than a measured
zero-cycle claim. [Costs](../../archive/experiments/pp-process-versions/rt-data/costs.csv) and
[896 full-syscall samples per arm, summarized](../../archive/experiments/pp-process-versions/rt-data/operation-costs.csv)
retain distributions and outliers; creation and linking costs remain real.
There is no causal speedup claim or comparison with the older GCC-built image.

The retained RT image has `CONFIG_NET=n` and no modules. Coordination uses
pipes and cross-group object files inherited through fork, rather than
SCM_RIGHTS. A separate compiled-only regression on the older NET-enabled Linux
#63 keeps the socket/SCM_RIGHTS path: all 630 checks, eight cold refusals, four
ownership/error controls, fourteen producer/consumer unload/reload controls,
and six manager context/size/type controls pass with the shared publisher.

Raw final execution is `results/pp-rt-combined-20261016-05/`. Earlier complete
paired runs `-03/` and `-04/` use fresh instances of the same combined manager
for publication; `-05/` uses the actual live instance. Module regressions are
`results/pp-rt-regression-20261016-{01,02}/`, with `-02/` covering the final client.
Focused native image construction and
its failures are `results/pp-rt-image-20261016-{01,02,03,04}/`; runtime build /
setup failures are `results/pp-rt-combined-20261016-{01,02}/`.
[All attempts](../../archive/experiments/pp-process-versions/rt-data/attempts.csv), [outcomes](../../archive/experiments/pp-process-versions/rt-data/outcomes.csv),
[phases](../../archive/experiments/pp-process-versions/rt-data/phases.csv), [entry journal](../../archive/experiments/pp-process-versions/rt-data/rt-integration.csv),
[manager programs](../../archive/experiments/pp-process-versions/rt-data/manager-programs.csv), [requests](../../archive/experiments/pp-process-versions/rt-data/requests.csv),
[lifetime](../../archive/experiments/pp-process-versions/rt-data/lifetime.csv), [default compatibility](../../archive/experiments/pp-process-versions/rt-data/compatibility.csv)
and [regression](../../archive/experiments/pp-process-versions/rt-data/regression.csv) are extracted by `rt_report.py`.

The focused image appends two native C objects (view service and diagnostic
owner) to RT's retained native aggregate, using its matching frozen headers and
normal Linux native linking/BTF generation. It runs no eBPF whole-image batch.
Its identity remains Linux 7.1.8 #6, Clang/LLD 18.1.3, with the retained older
pair-entry API. That substrate already has a historical 2,048-subprogram cap;
this run changes no limit and its one/two-function graphs do not establish
pristine upstream-budget admission. The image, matching headers/configuration,
native objects, compiler/tool snapshots, policy objects, JIT bytes, verifier
logs, initramfs commands and guest output are compressed in the cited raw
directories. No new kernel commit or parent gitlink is needed for this step.

This demonstrates process-specific memory-object policy on the shared RT
linking contract, with a real RT entry active. General per-process direct-call
routing, ordinary anonymous mappings, shared scheduler policy, and integration
with RT's full current multi-entry workload remain open. The diagnostic device
and native oracle are experimental carriers, not new product KOperations.

After evidence commit `d30bc603e` reached origin/main, both owned PP build
trees were removed with zero live file/cwd references. The
[retirement extract](../../archive/experiments/pp-process-versions/rt-data/build-retirement.csv) records 756,883,456 allocated
bytes released. Raw image/SDK and execution evidence remain; borrowed trees
were untouched and no `.build/pp-*` tree remains. The raw retirement record is
`results/pp-rt-combined-20261016-05/build-retirement.json.gz`.
