# A real BusyBox entry switched after callback quiescence

The compiled runtime switches two separately compiled versions of original
Linux `__x64_sys_rseq`, WK ID3894, while actual BusyBox startup calls and
explicit syscalls reach that entry. Separate four-vCPU, 1 GiB KVM guests match
512 explicit cases and eight BusyBox workloads, with zero failures. Eight
held old callbacks retain their version through return; each update publishes
new calls while held and returns only after release and callback quiescence.
All forty expected update refusals preserve the complete binding journal.
This extends the [preceding load/link step](analysis.md) to synchronous
code-only switching of one stateless original, not to a stateful Linux group.

## What executes

The source is the same selected RSEQ-disabled stub, input SHA256
`a08918184982b1370a071c3c17eb5e1ca2eaf5e38a8bf15dfd01081026637dce`.
It ignores `const struct pt_regs *` and returns `-38` for every input.
Version two optimizes the same source and renames its symbol; its original
body and result are unchanged. Each object includes an entry adapter, its
original as an independently checked global subprogram, and private test
loop helpers. Import binding preserves complete source prototypes and the
previously checked unused-argument adaptation. There are no native-set imports
inside this leaf. The current open-boundary stage permits other components'
registered native callees; it does not enlarge this test's source closure.

An `fmod_ret` adapter calls the original directly exactly once. Its nonzero
signed-32-bit return suppresses the native entry using the existing attachment
semantics. Whole-domain checks for both originals return exactly `-38`.
No native-body instruction counter is available; suppression is inferred
from that checked domain and attachment semantics, not measured inside the
native body. Successful/zero-returning and void functions need another complete
entry interface. Other Linux source functions remain native in this fixture.

The compiled publication policy is `runtime/link/compiled/tracing.c`, using
`load.c` for actual load/attach/update calls through the existing privileged
syscall-program helper. Its single cold owner retains the link and program
FDs. The journal distinguishes the last quiesced epoch from the pending new
program; stale epochs and overflow refuse before publication. On kernel
refusal it restores the old binding, clearing pending state. On success it
commits the new FD and epoch after the old callback grace period completes.
No ordinary source call reads this journal or performs a version lookup.

L1 adds `BPF_LINK_UPDATE` to native non-sleepable tracing links and to the
existing syscall-program helper's allowed commands. Under the existing
trampoline mutex, it compares the expected old program and the new program's
kind, attachment type, exact target BTF object and function ID. Sleepable,
session, extension and BPF-target links are outside this operation. Helper
requests reject other link operations on the retained link itself, avoiding
both descriptor reuse and a sleepable update's Tasks Trace wait on its own
syscall BPF invocation. The current old program's incoming reference remains
valid through update and grace periods. A new program reference transfers
to the link only on success.

The existing trampoline builder creates and publishes the new immutable image.
Preparation failure restores the link's old program pointer; existing native
image failure handling remains responsible for its own preparation/patching
contract. After publication, Tasks RCU, ordinary RCU and Tasks RCU grace
periods drain entry prelude, non-sleepable execution and return epilogue before
the old link reference is put. Existing trampoline image retirement remains
unchanged. The updater retains its mutex through these cold waits; ordinary
callbacks acquire no such mutex. The test observes old callback completion,
not final physical image deallocation. No verifier rule, budget, JIT analysis,
new KOperation or project-specific code cache is involved.

## Image and compiler identities

Raw image preparation is in `results/rt-rseq-switch-image-20261014-01/` and
`results/rt-rseq-switch-image-20261014-02/`. Its kernel source base is
`215e4ffe8eb0f7010d3cd4d690b90ca9b2668526`; the first root retains the exact
three-file patch and source snapshots. Only `syscall.o` and `trampoline.o`
are newly compiled; the native image is relinked from retained native Linux
objects, including its existing strict typed-store/global-argument verifier
object. The image is
`.build/rt-rseq-switch-20261014-01/image-final/arch/x86/boot/bzImage`, SHA256
`d24da766b82c4cc755a7847a92b1b596885aa5400c2f58c921501572af38dafa`.
The generic L1 change is kernel commit
`ad46fc7cc3d647fb05387edb6759874233caa813`.
The target's actual BTF ID is27492. The reused version object still reports
Linux7.1.8 #6 October12; that string is not a new source revision claim.
The actual command stream, available pahole1.31 identity and compressed
encoder, readbacks and source patch remain in the raw image roots. The
committed image builder reproduces that thin-link recipe with an explicit
encoder path; the successful recovery used the `image-final` output directory.
No whole-image eBPF compilation/admission batch ran.

The final run freezes source/compiler and runtime/compiler bundles separately
from `results/rt-busybox-rseq-entry-20261014-06/`, with their recorded lowering
stages. It also retains the generic context, import, version and ELF/BTF tools.
Source and runtime bundles contain identically named but different plugins;
exact archive root prefixes must be retained. `run_minmax.py` now accepts an
explicit compiler namespace and rejects nested diagnostic basename matches.
The retained-reader host control checks both prefixes, missing roots and
nested archives. This repairs observed artifact recovery errors without
adding an execution gate or new compiler policy.

Both source components have180 slots and five function records. JIT sizes
are886 and887 bytes, and verification processes387 and388 instructions,
respectively, independently checking each original. The compiled manager
processes242. The instruction limit remains1,000,000. These are actual
compiler/verifier readbacks, not estimates from source size.

## KVM protocol and measurements

Final raw output is `results/rt-rseq-switch-20261014-06/`, including source
snapshots, compiler records, prepared objects, verifier logs, separate native
and compiled consoles, case results, counters and the compressed work tree.
The controller's fixed case corpus matches byte-for-byte across guests.
Each of eight BusyBox copy/compare outputs has16 lines and matches the native
workload. Native executes the actual native syscall throughout; its control
thread makes the same source call but is not artificially held inside native
kernel code. Native has1296 actual rseq exits and no compiled source calls.

In compiled mode the test arms a version-local diagnostic callback for one
thread before its direct original call. A bounded private loop holds that
callback while BusyBox runs and a second thread invokes the compiled runtime
update. A third stream of actual syscalls observes new-version completion.
All eight updates are still pending with the old callback held; first/last
callback markers both identify the original version and no hold times out.
The journal is UPDATING with the old epoch during the wait, then BOUND with
its next epoch after update returns. Thirty-two post-update calls per trial
leave old-version counts unchanged. Each original body is called once per
completed source entry. The stable diagnostic observer is a separate syscall
exit tracepoint: replacing an entry trampoline can deliberately skip that
image's fexit path, so an observer on the replaced image cannot conserve exits.

Compiled counts are6157 for version one and6711 for version two, totaling
12868, equal to the independent actual syscall exit count. All entry, direct
original and completion counters agree; all bad-version/return counters are
zero. Subtracting512 fixed cases,256 post-update probes, eight held calls and
11572 publication probes leaves520 BusyBox startup calls,65 per workload.
This attribution follows the test's counted call inventory and independent
conservation; it is not a new whole-BusyBox function census.

Five refusal controls run in every trial: stale compiled epoch(-116), stale
expected program(-1), wrong attachment context(-22), wrong BTF target(-22)
and sleepable candidate(-22). Context, target and sleepable refusals go through
the compiled journal; stale program tests the low-level compare directly.
Every complete pre/post journal is identical after those controls. The wrong
target and sleepable candidates are load-only and are never attached. No OOM
or partial machine-patch fault was injected; this is not exhaustive failure
rollback coverage.

| Observation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Publication observed from update thread start |1.611 ms|2.052 ms|2.915 ms|
| Full synchronous update return |247.184 ms|258.813 ms|355.011 ms|
| Hold release to update return |244.535 ms|256.825 ms|353.141 ms|
| Native instrumented syscall |160 ns|180 ns|8041 ns|
| Compiled instrumented syscall |180 ns|190 ns|195644 ns|

Publication timing is an upper bound observed by probes, including thread
startup, rather than an exact clock at the native patch. Update timing includes
the deliberately held callback and full grace periods. Ordinary samples include
clock reading, diagnostic counters/hold checks, independent exit observation
and surrounding test transport; their10 ns median difference does not isolate
the cost of switching support or establish zero overhead. Production binding
adds no ordinary-call lookup or per-call accounting; the fixture's diagnostic
entry code is explicitly additional instrumentation.

The fresh first-entry regression
`results/rt-rseq-switch-loading-regression-20261014-01/` uses this new image in
separate native/compiled KVM guests. Its192 explicit cases, installed129 compiled
calls (including65 BusyBox starts), load/close behavior and27 extracted checks
all pass. The component executable equals the preceding step's; the complete
manager object differs as expected after adding cold APIs. The old close test
still makes no synchronous link-removal or physical code-free claim.

## Counterexamples and retained attempts

[Attempt extract](switch-attempts.csv) covers all nine raw roots. Image attempt01
compiles the two objects and links native code but stops at an encoder path
retired by shared cleanup. Attempt02 selects available pahole1.31 and completes
the final image. Checkpatch reports zero errors and one ENOTSUPP warning in
the non-JIT stub, consistent with adjacent existing stubs; no non-JIT execution
is claimed. Switch attempt01 stops on the retired original runtime compiler
path; recovery uses the preceding retained bundle with its separate runtime
namespace. Attempt02 fixes a C++ transport struct name hidden by a variable.
Neither starts KVM.

`results/rt-rseq-switch-20261014-03/` completes the native oracle but refuses the
compiled callback after71 processed instructions: the private loop callback's
return loses its required0..1 bound when left as an independently checked
global. Attempt04 shows atomic polling alone does not fix it. Applying the
existing context packager and subprogram finalizer makes the generated private
callback static while retaining the actual original as independently checked.
Attempt05 then admits both originals, but stops before entry registration
because the chosen negative-control symbol getpid is absent from the image's
BTF; close supplies an actual BTF target in final attempt06. Failed compiled
loads are not credited with source execution. The complete final pair and
fresh earlier-loading regression are distinct from those failed attempts.

All cited raw files remain compressed; expanded failed work is removed only
after this analysis and extracts have been pushed and its archive checked.
No canonical IR, BTF or images are copied or discarded. The source/component
executables, logs and actual failures are retained, without a replayed
whole-image batch.

## Remaining runtime scope

This is one stateless exported original, with no changed owned layout and no
source registration effects. It does not advance the WK admission denominator
or establish the requested group/80% target. The previous private file-reference
layout result remains separate from real Linux caller routing. New/old immutable
code may coexist during the grace period; incompatible types or shared state
still require complete all-user closure, quiescence and one-epoch republication.
Callbacks/timers/work/operations-table inverse integration, lock and device
contexts, waits, saved code references and all-user migration with rollback
remain obligations. Both versions stay loaded through all eight trials;
physical code/storage reclamation and synchronous removal are not measured.
