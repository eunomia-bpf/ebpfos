# Real function checks and host-test cleanup

**Current priority.** The operator now puts per-rung compiled-body KVM loading
(A) and AOT boot/native matching (B) first, rung 1 before higher rungs. Other
smoke work and the approved 270-test cleanup wait. No host tests have been
deleted. The current A/B status is `/workspaces/.agent-state/full-test/functions.md`.

**Latest rung 1 result, November 1: A and B pass.** The matching Native49
source was retained from the completed production UNITS compile/cache run.
V6 full binding and complete real-KVM export pass. The production AOT builder
consumes that final export manifest and produces image #51, which boots and
matches native #49 for the configured BusyBox, console and block workloads.
The complete existing continuation exits 0. Earlier frame and BTF metadata
failures remain below with their actual interruptions and fixes. Rung 2 is
next; no higher-rung or all-kernel-path pass is claimed.

**Completed rung 1 setup.** Native and AOT report Linux 7.1.8+ builds #49
and #51, with Ubuntu Clang/LLD 18.1.3. The modified upstream BPF emitter is
repair `5adb71385c` (immutable v6 producer14cafa), integrated by IMAGE
`e6ce1c9a90`. This is the retained matching image/source cohort, not an
asserted clean kernel checkout. All retained bodies go through the existing
binding/export path; no Source compile or preparation is replayed and no
individual body is selected. The final input is
`/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/full-export-line-info/manifest.json`.
The two real KVM workload guests use host CPU and 2048 MiB each. Commands,
serial output and actual load/tier receipts remain in
`results/rung1-minimal/native49-frame-memory/`.

| Completed rung 1 stage | Verdict | Wall time | Stable receipt |
|---|---|---:|---|
| Full v6 binding/re-emission | Pass | 550.1974 s | `v6-completed-bind-status.json` |
| Complete production KVM export (A) | Pass | 900.9303 s | `v6-completed-export-status.json` |
| Production AOT link | Pass | 167.0693 s | `function-check/link-01-minimal/0-status.json` |
| Existing AOT boot/native comparison (B), including its link | Pass | 181.2240 s | `v6-completed-aot-status.json` |
| Whole existing continuation | Pass | 1632.3658 s | `v6-completed-continuation-status.json` |

Both guests return 0 and print `EBPFOS` followed by sorted `1`, `2`, `3`.
The block check reports `/tmp/block-head: OK` and device size2048. Captured
console bytes are exactly `EBPFOS-VIRTIO-CONSOLE` in both arms;
`function-check/boot-01-minimal/comparison.csv` records every configured match.
Rung 1 disables networking, so this result contains no network exercise.
The passing image/vmlinux pair is retained under
`/workspaces/TEST-inputs/rung1-native49-aot-pass/`. Canonical TEST input paths
are populated from this same cohort, retaining the prior Native32 files;
the canonical recipe now selects Native49 and v6 at both census and binding.
Only rung 1 changes. A read-only handoff review confirms the copied native
inputs, flags, final manifest and AOT bytes match the passing cohort
(`results/test-20261101T050443Z/canonical-review.json`). No test code changed
and no additional guest was run. A queued synthetic recipe rerun was canceled
before pytest started; it supplies no test result.

**Rung 2 A failed during Source extraction; B did not run.** The sole
continuation2014007 used matching network capture42 (kernel34d129c5 with
recorded shared drafts), the UNITS-based v6 profile, actual source-modules.json
and shared cache. Source stage0 exits1 after 3342.6376s: the units reader died
with SIGKILL9. A exits1 after 3342.9508s and the continuation exits1 after
3342.9582s. No preparation, load/export or B ran. The cgroup OOM-kill counter
rose from0 to1. This is a resource interruption, not a compiler/verifier
refusal or a native-tier decision. A concurrent unrelated catalog held about
3GiB while available memory was about4GiB; its contribution was observed,
not established as the sole cause. No introducing code commit or previously
passing matched-network Source baseline is asserted.

Original terminal logs/statuses and partial compilation metadata are retained
under `results/rung2-network/current-v6/test-first-source-interruption/`;
central `20261101T053230Z.{log,rc}` records the failed attempt. Durable unit
inputs/outputs and shared-cache results remain available. The catalog has
since been deferred and available memory recovered. IMAGE owns the existing
cache-based recovery and runner edits; COMPILER owns the generic extractor
memory class. TEST starts no second Source pipeline, guest, memory cap or
native exception. Recovery has no new A/B2 verdict yet. The first warm-cache recovery2287867
was deliberately stopped for a qualified producer handover, with actual
A/all statuses1 (851.3664/851.3685s) and no producer-stage terminal receipt;
that is not a second OOM or compiler rejection. Original interruption and
intentional switch remain separate under `source-oom-failure/` and
`global-types-profile-switch/`.

The new sole recovery2294702 uses the qualified global-type profile
`/workspaces/asm-inputs/build/rung2-compiler-global-types` (source7fea46a53d),
with only the units reader changed. Lowering, packager and v6 backend are
unchanged. Controlled cases preserve emitted unit bytes/manifests and reduce
shared-global metadata memory; normal-verifier Native49 split-product/native
comparison passes in5.3285s. This does not prove full-network memory use or
completion. IMAGE's checkpoint recovery fix59a53f4d82 separately passes an
actual retained Native42 body load/export after a controlled failed step
(6.1599s), without invoking the body or completing A/B2.

Both published changes are adopted by IMAGE36c9644b32 in the same existing
A/B route, with the native42/source/output/cache unchanged and no old/new
Source overlap. The canonical TEST profile now agrees with that active
producer. The original SIGKILL remains a resource interruption; intentional
handover and focused qualification are not new functional failures or a
full A/B pass. Reports: [checkpoint recovery](../aot/a3d/rung2/checkpoint-recovery/analysis.md)
and [global type sharing](../p-compiler/global-type-sharing/analysis.md).
The earlier network35 image is not substituted. TEST's canonical rung 2 recipe now targets this current capture and profile.
IMAGE's root-route update had made its runtime oracle current while the TEST
A commands still named the earlier network capture. This data-only wiring
correction aligns both sides before future checks; the actual running IMAGE
continuation was already coherent and remains unchanged. Current native
input copies match the capture, older TEST outputs are retained separately,
and no final manifest or AOT image is substituted. The existing focused
A/B-output-consumption host check and actual-cohort review pass in 0.9836s
(`results/test-20261101T060718Z/`). This is no A/B2 execution pass and starts
no duplicate Source, preparation, guest or B.

The separate GCC exporter allocation repair `73541e8b34` (userspace libbpf
`af64aef842`) passes its existing alias/index unit and production build.
COMPILER's freshly GCC-built exporter also passes actual Native49 KVM
load/export in 6.6664 seconds, without invoking the body. TEST retains that
completed control at central `20261101T053306Z.{log,rc}` and
`results/asm/kallsyms-allocation-kvm/`. This does not change the network
capture or its already-built successful Clang exporter. Original failure and
resolution remain at `results/rung2-network/current-v6/gcc-build-resolution.json`;
no matching-input rewrite, source replay or duplicate guest followed.

The initial frame candidate failed a focused host check. Its production-
packaged high-register fixture compiles with the retained Native49 backend,
but exits 8 with `bpf-codegen-frame-asm-63ca7ad53abe0021` at tested source
`fb62f2689c`: `inline assembly requires more registers than available`.
This is a host compiler regression, not a verifier rejection. COMPILER owns
the transfer-frame repair, and IMAGE owns the sole full continuation. IMAGE
intentionally cancelled the earlier binding (exit -15); successful source and
preparation remain reusable. No repaired B verdict is claimed.

| Repair diagnostic | Result | Wall time | Raw evidence |
|---|---|---:|---|
| Atomic backend publication | Pass | 0.4071 s | `results/test-20261101T032527Z/` |
| Init-frame and source-section preparation controls | Pass | 1.6140 s | `results/test-20261101T033201Z/host.xml` |
| Packaged high-register input, retained Native49 backend | Pass, exit 0 | 0.0220 s | `results/test-20261101T033201Z/retained-command.json` |
| Same input, proposed frame backend | Fail, exit 8 | 0.0185 s | `results/test-20261101T033201Z/frame-candidate-output.log` |

The next uncommitted `transfer-frame-v2` candidate fails the same packaged
input with a different diagnostic: high-byte transfers use `%r14` memory
addressing, requiring a REX prefix that `%ah/%bh/%ch/%dh` cannot encode.
The existing native-sequence test reproduces this after production packaging;
the align2/8/32 local-frame test passes. Raw commands and diagnostics are in
`results/test-20261101T033812Z/`. The exact producer is retained at
`/workspaces/TEST-inputs/frame-transfer-20261101T033812Z`. COMPILER received
this follow-up; it is not attributed to a new committed change or to KVM.

The uncommitted v3 producer clears the same host controls: the packaged
high-register input emits, and both packaged native-sequence and local-frame
checks pass (`results/test-20261101T034029Z/`). COMPILER's existing focused
real-KVM control then supplies the decisive counterexample: native prints
`high-byte result 246` and exits 0; the linked JIT body exits 139 with empty
output. Its trusted export and link had succeeded. The run exits 1 after
14.4787 seconds; raw `results/asm/native-local-base-transfer-kvm/` and central
`20261101T034202Z.{log,rc}` retain that completed execution. TEST did not launch
a duplicate guest. The producer remains unqualified, COMPILER owns repair,
and IMAGE's full retry remains stopped. This does not attribute a new main
regression or establish any repaired whole-image boot result.

The retained v3 linked object narrows the execution failure: its first
output capture at offset `0x93` writes EDI, but later captures still use RDI
as their shared memory address. The disassembly is
`results/test-20261101T034029Z/v3-linked-disassembly.txt`; exact failed inputs
remain under `/workspaces/TEST-inputs/transfer-v3-execution-failure/`.
This is an observed output/address overlap, not a runtime fault-PC claim.
The next uncommitted v4 producer emits the same input, but fails the existing
strengthened test requiring address/output registers to be disjoint. The
local-frame alignment control passes. Raw `results/test-20261101T034417Z/`
retains this host qualification; no v4 guest or full retry was launched.

The v5 candidate passes the focused qualification. TEST independently
compiles the same packaged input and passes the existing native-sequence
address/output separation and align2/8/32 controls. COMPILER's completed
real-KVM comparison now has both native and linked JIT exit 0 and print
`high-byte result 246`; its check takes 12.9484 seconds. Raw
`results/test-20261101T034927Z/` and
`results/asm/native-local-base-transfer-v5-kvm/`, with central
`20261101T034927Z.{log,rc}`, retain the successful checks. TEST kept the exact
producer at `/workspaces/TEST-inputs/frame-transfer-20261101T034927Z` and did
not duplicate the guest. COMPILER owns source publication and the final
versioned producer handoff; IMAGE owns the existing full continuation.
This focused execution pass clears the observed transfer regression, but
rung 1 A/B stay at their completed initial verdicts until the full retry runs.

These focused host diagnostics support repair selection only. They leave the
completed matching rung 1 A pass and actual KVM B failure unchanged.

**Question.** Do the eight requested design functions work on real images and
workloads, and which host tests are needed to guard their mechanisms within
the maintainer's limit of 300 pytest items plus lit cases?

**State.** TEST is now the standing test agent; it continues without a STOP
file. The initial function checks and current priority results are below.
`TESTCLEAN-KEEP` is approved for the 270 entries in
`/workspaces/.state/notes/TEST/review/keep.csv`, together with KVM
checks and their helpers. Deletion remains paused for the A/B priority. No
unit-test reduction or speedup is claimed.

**Setup.** The existing `make kvm-test` selects `function_check` tests. No
measurement command runs and no kernel coverage totals are reported. The
configuration is [config.json](config.json), the proposed host behavior map is
[keep.csv](keep.csv), and individual outcomes are in [results.csv](results.csv).
Raw commands, verifier output, guest output, serial logs and pytest failures
remain under `results/testclean-functions/` and
`results/testclean-live-continuous/`.

The guests use real KVM, four virtual CPUs and 2048 MiB RAM. The verification
control uses VERIFIER's Linux 7.1.8+ build #32, October 31 18:05 UTC. LIVEAOT
supplies Linux 7.1.8+ native #5 and AOT #6, October 30. Per-scope checks use
the retained Linux 7.1.8 page-table prototype build #5, October 29, with
PCID/LA57 disabled. SECTION supplies Linux 7.1.8 native #280 and AOT #281.
These are producer artifacts, not builds of an asserted clean current kernel
commit. Guest command records retain the image identities actually used.

The later strict full-configuration check uses TEST's own prepared Kbuild
directory, copied from the producer's saved outputs, and the same matched
native input. The normal production AOT build performs its link, objtool,
BTF and boot compression and produces Linux 7.1.8 AOT build #282. That freshly
packaged image boots against SECTION native #280. Initial container checks used AOTDEMO's extended startup-AOT build #2.
The final result uses its matched `component-aot-fixed` pair, with original
`ovl_fsync` required in the linked AOT entry records and a normally verified
changed version. Neither case establishes full-source completion of the
configuration ladder.

The verification control uses Ubuntu Clang/LLVM 18.1.3 and the shared
`whole_kernel/bpf_codegen.cpp` tool from this checkout; its complete commands
are in `results/testclean-functions/default-scope-compiler/build.json`.
This is not a claim that an unmodified upstream backend produced its output.

| Requested function | Result | Evidence and owner of failure |
|---|---|---|
| Compile per rung | **Rung1 passes; A2 fails during Source extraction** | Matching network Source reader died SIGKILL9; cgroup OOM-kill counter increased. Stage0/A/continuation exit1, with no preparation/load/export/B. Resource interruption, not a compiler/native-tier verdict. Partial/cache products retained. Raw `results/rung2-network/current-v6/test-first-source-interruption/`; IMAGE owns recovery, COMPILER owns memory class. |
| Verification | **Pass**, coherent committed ABI rerun and source control | PCTX's requested committed-fixture run passes the existing Native-symbol, mixed-call and variadic controls. The earlier failing build captured a later provider draft and remains retained; no committed semantic regression is established. The primary source-verification check also passes. `results/test-20261031T224507Z/`. |
| AOT boot per rung | **Rung1 passes; B2 did not run** | Rung1 AOT51 matches Native49 for its configured BusyBox, console and block outputs. Network Source interruption prevented reaching A2 load/export and automatic B2. No network boot result is inferred. |
| Full-configuration AOT link and boot | **Pass**, fresh packaged image | Initial relinking failed on retired constant-pool inputs. IMAGE `3847324c8c` supplies durable recovered inputs. The stricter TEST check now runs the production builder and boots its fresh build #282 against native #280, with matching BusyBox output. `results/test-20261031T184149Z/aot/full-configuration/`. |
| Runtime path | **Full Native9 attempt fails before publication; earlier finite controls pass** | The full native-image transaction loads bodies but cannot publish private target `entry_prepare` (-2). No linked workload/restoration occurs. LINK b080b29af7 separately passes private-call holder closure in host and Native49 KVM compiled export/link/execution; full holder-publication integration remains open. Raw `results/link-rung1-cursor-runtime/` and `results/link-rung1-private-imports/`. Earlier scoped continuing-worker controls remain finite passes. |
| Live replacement and rollback | **Current AOT51 diagnostic fails before publication; earlier finite controls pass** | The matching `test_source_live_replace[aot-entry]` retry returns image-link ENOENT (-2), so replacement and rollback do not occur. LINK owns the unresolved diagnosis. Retained-unit component composition separately passes compiled export/link/native execution; it does not establish live publication/restoration. Raw `results/link-rung1-retained-components/`. Earlier scoped continuing-worker results remain bounded passes. |
| Per-scope versions | **Pass**, original AOT workload component and verified changed version | The stronger test requires original `ovl_fsync` in linked AOT entry records. On the final component-AOT image, two containers share lower-file pages, select independent versions, keep reading through switches/rollback, and retire BPF programs, links and maps. `results/test-20261031T200702Z/scope-aot/`. |
| Performance baseline | **Pass**, times recorded without a threshold | The identical syscall workload runs on SECTION's retained native/AOT pair with matching functional output. `aot/performance/timings.csv`. |

The complete selected run records eight passing cases and thirteen failing
cases in 134.76 seconds. The later continuing-workload change has four passing
focused KVM cases in 19.94 seconds. Focused host checks pass: 13 items in
61.77 seconds; the final rung-only host check passes seven items in 55.86
seconds. These are test results, not counts of kernel functions.

| Performance arm | Workload time | Workload |
|---|---|---|
| Native | 1,783,264 ns | 32,769 syscall-workload operations |
| AOT | 2,084,901 ns | Identical workload and operation count |

This one pair is a functional timing baseline. It supplies no performance
threshold, confidence interval or general speed claim.

| Host suite state | Pytest items | Lit cases | Total unit tests | `make test` wall time |
|---|---:|---:|---:|---|
| Saved central run before cleanup, October 31 09:38 UTC | 2,419 selected | 557 discovered | 2,976 | About 42 minutes, ending 10:20 UTC; log has minute-resolution start/end. Run failed with three pytest failures. |
| Current pre-deletion collection | 2,466 selected | 557 existing cases | 3,023 | No full run by TESTCLEAN. Collection itself took 29.61 seconds. |
| Standing TEST pre-cleanup run, October 31 19:21 UTC | 2,464 selected | 557 discovered | 3,021 | 2,546.83 seconds (42 minutes 26.83 seconds); Make exit 2, nine pytest failures; no lit failures. |
| Post-repair pre-cleanup run, October 31 20:40 UTC | 2,468 selected | 557 discovered | 3,025 | 1,635.77 seconds (27 minutes 15.77 seconds); Make exit 2, two pytest failures; no lit failures. |
| Proposed keep set | 206 | 64 | 270 | Pending deletion and the central full run; no speedup claimed. |
| After cleanup | Not performed | Not performed | Not performed | Approved cleanup remains paused for A/B priority. |

The saved baseline's pytest work took 1416.69 seconds and lit took 1107.85
seconds. Their sum is not an independently timed whole Make invocation.
The baseline and current collection are different shared-checkout snapshots;
their test totals must not be presented as a cleanup delta. Raw copies are
`results/testclean-functions/before-make-test.log` and
`before-host-collection.log`.

The separate full Native9 runtime attempt exits 1 in 2298.0214 seconds,
after body loading and before publication: `entry_prepare` exists in native
ELF with a private convention, but has no native BTF FUNC target. This is an
initial full-cohort integration failure, not an identified regression from a
previous passing full cohort. LINK's generic retained-private-callee closure
repair b080b29af7 passes existing host controls (31.0435s) and real Native49
KVM compiled export/link/execution (18.3011s). It does not complete full live
publication or restoration. TEST retains those actual runs centrally at
`20261101T055008Z` (full failure) and `20261101T055022Z` (focused pass), without
another guest. The earlier finite live/holder controls remain separate.
Network A/B2 continues with its own matching inputs and unchanged producer.

LINK's retained-unit component intake `fab014f114` passes its existing
host controls in 64.1594s and Native49 KVM component export/link/linked
execution in 18.2280s, without replaying Source extraction or lowering.
The needed current-image replacement check still fails: matching AOT51
`test_source_live_replace[aot-entry]` exits1 in 12.4315s before publication,
with `image-link: No such file or directory (-2)`. Its cause is unresolved;
no breaking commit or previously passing matched AOT51 baseline is asserted.
The earlier freed-init-text explanation was disproved. Raw receipts are
`results/link-rung1-retained-components/`; central `20261101T061648Z.{log,rc}`
retains the latest function failure. Neither the focused component pass nor
the failed publication proves replacement or restoration. Older LIVEAOT
fixture incompatibility is a separate diagnostic, not a new regression.
The passing rung1 A/B and active network A/B2 remain separate.

**Limits.** The verifier test is a representative compiler/verifier execution
control, not verification of each configured image. Runtime/live checks cover
the supplied source bodies, not every Linux definition. The per-scope mapping
code remains a Native staged exception even in the startup-AOT image. The
performance pair boots retained SECTION artifacts. The strict full-link test
now packages and boots its new image; this closes the earlier test's gap of
booting a previously packaged artifact after a separate relocatable link.
No missing input is described as a verifier or compiler rejection.

**Conclusion.** Real verification, runtime restoration, continuing-workload
replacement, concurrent versions of an original AOT workload component, fresh full-configuration
link/boot and a native/AOT timing baseline pass within the stated scope.
Rung 1 now completes A and B: the complete v6 production export passes,
and the resulting AOT #51 image boots with the configured BusyBox, console
and block output matching native #49. This finite workload result establishes
neither all kernel paths nor networking in the minimal configuration.
Full Native9 runtime publication and current AOT51 replacement remain
incomplete and LINK-owned. Focused private-call/retained-component execution
passes do not establish either full restoration or live replacement.
Rung2's first matching Source attempt was interrupted by SIGKILL with OOM
evidence before any load/boot check. Its cache and durable products are
retained for the sole existing recovery. No network or higher-rung execution
pass, native exception or compiler-code regression is inferred. The earlier interrupted TEST attempt remains
retained with actual exit unknown and assigned infrastructure status 125.
The approved 270-test cleanup and its after-time remain unfinished while A/B
take priority; no reduction or speedup is claimed.

Standing TEST reran the function checks at HEAD `a8fa35d5ac` with shared drafts
present. The same missing-input failures remain, and a newly added AOTDEMO
scope test skips without its supplied inputs; no AOT container result is
claimed for that skip. The fresh log and exit status are
`/workspaces/.agent-state/full-test/20261031T182344Z.log` and `.rc`.
The eight-function status table is
`/workspaces/.agent-state/full-test/functions.md`. IMAGE/RUNG1 received the
missing recipe/image and retired full-link-input failures with rerun commands,
and its existing `resume.sh` entry point was invoked. A causative production
commit for missing artifacts was not established; introducing a check in
`4481122551` does not establish a compiler regression.

Focused publication checks for the new upstream-integration change found
`PublicationGitTests::test_dirty_divergence_keeps_pending_receipt_and_remote`
expecting a refusal for non-overlapping dirty histories. The pre-`258f63913f`
implementation already fails that assertion; loading the pre-`ea3520f674`
implementation makes it pass. The intervening AUDIT integration change
permits this merge while preserving drafts. This is a stale expectation,
without evidence of an unsafe merge. The active COMPILER/ASM workstream received
the failure, attribution and rerun command; TEST did not change its code.
Raw focused and attribution logs are retained under
`results/test-standing-setup/` and the central timestamp log directory.
COMPILER repaired the existing assertion in `50732f6b29`; the subsequent
publication and native-width host checks pass, and the verification function
and native ABI KVM checks pass on the supplied VERIFIER build #33. These host
diagnostics do not replace KVM function evidence. The later strict AOT run in
`results/test-20261031T184149Z/` passes both newly packaged full-configuration
boot and concurrent AOT container versions. The later full-suite result for
the cross-module changes is recorded below.

The subsequent typed native-result ABI KVM check passes after `b6027a51d5`.
The verified module-storage KVM check for LINK `5f404ef4ea` also passes.
TEST's first output-directory setup made `image_inputs` mandatory and broke
the generic recipe fixture. The setup is now optional; the focused recipe,
export and encoder host checks pass. Image-building recipes use TEST-owned
outputs and the one TEST Kbuild directory, while taking their matched native
objects from the producer. The full host/lit suite finishes under the
Makefile lock in `20261031T192121Z.log`, with Make exit 2 in 2,546.83
seconds. Lit has 360 passes, 197 unsupported cases and no failures. Its
host phase finishes with nine failures, 2,346 passes and 109 skips in
1,594.19 seconds. Seven link errors follow AUDIT `6728977455`, which
extracted the operations-map creator without adding its existing object to
these loader/fixture link commands. Active LINK received the exact errors
and rerun command and prepared the consumer repair. Two verifier fixtures
were collected before `3b015b3dc5` while their kernel helpers changed during
the run; the completed commit updates those fixtures. VERIFIER received
that integration mismatch, and current host and KVM follow-ups are queued.
No new KVM failure is inferred from these host diagnostics.
An earlier launch at `20261031T191949Z` exited 127 before Make because the
external `/usr/bin/time` program is absent. The running retry uses Bash's
builtin timing. Both launch records remain in the central log directory.

The fresh `20261031T195107Z` host rerun passes the original shared-map
link failures and verifier-fixture mismatches. It has four different failures
in LINK's pending `table_argument` test branch against the retained
pre-table reader. The earlier scalar and direct-argument branches complete;
no regression in the committed direct-argument rule is established. LINK
received the failing inputs, pending diff and rerun command and was resumed.
The same run passes the native ABI KVM check (39.60 seconds) and the
returned-argument caller-publication KVM check (18.33 seconds).

The strengthened per-scope check initially fails before guest startup because
TEST's queued command still points at the preliminary startup-only image.
AOTDEMO's final handoff supplies the immutable `component-aot-fixed` pair;
using it passes in 21.20 seconds (`results/test-20261031T200702Z/`). The
original exercised overlay fsync body runs as trusted AOT eBPF after its
normal verifier rejection, and the selected changed body verifies normally.
Both workers retain their open descriptors and shared lower pages throughout.
This supersedes the weaker startup-only result for the per-scope function;
full-source conversion remains a separate IMAGE check. The documented Make
command now selects the final pair. No after-cleanup suite or speedup is
claimed while keep-set approval is absent.

Standing TEST validates LINK `96da736c48` with its matching readonly-table
reader: all eight focused host cases pass in 7.30 seconds, and the optimized
Source caller KVM check passes in 18.35 seconds. This clears the four earlier
pending-table/retained-reader failures. The positive transaction remains
narrower than complete shared-member publication; LINK retains the raw
unoptimized-Source and wider preparation failures in its own report. The
previous shared-map consumer repair is now committed as `b1e85afd0e`; its
already-recorded focused pass remains the evidence for those same changes.

The subsequent current ABI run `20261031T202213Z` passes six host helpers
but fails KVM in 42.70 seconds with guest exit 13. Existing `int128_stack`
and `int128_rollback` lose normal load because their native incoming argument
area differs from BTF; trusted fallback returns wrong values. Record-result
and new record-argument cases pass individually. The producer codegen had
been rebuilt since the prior passing handoff and lost its split-value stack
alignment. TEST sends the exact failure and rerun command to VERIFIER/PCTX
and resumes it; this identifies an incomplete uncommitted producer rebuild,
not an isolated regression in committed `f49f4553f6`. Failed generated objects
and verifier logs remain under `results/test-20261031T202213Z/`.

The production source-verification function check passes independently in
18.64 seconds (`20261031T202519Z`). After PCTX restores the complete existing
calling convention, it executes TEST's exact locked `make kvm-test` rerun.
That real KVM run passes in 41.64 seconds: both split-int128 cases again load
normally, verify and return correct values. TEST retains the owner execution
receipt and full raw guest output in `results/test-20261031T202822Z/`; it does not
launch a duplicate guest. Four frame-transfer host controls also pass in
2.05 seconds (`20261031T202656Z`). The function table now records the repaired
ABI pass while preserving the failed attempt. No further full suite is run
for these focused repairs, and the keep-set approval is still absent.

The repaired record-argument/backend step is now committed as `da38f6b137`
(kernel `c546466bd9`). Its code is the already-tested repaired state above;
TEST does not repeat that KVM run solely because the drafts were committed.
The 269-test keep proposal now includes the ordinary outgoing by-value frame
regression and its volatile-read control, both passed in `20261031T202656Z`.
They replace the retired `legacy-empty` input case and the duplicate default-
fieldnames CSV retirement case. The current source-empty input test and the
explicit-fieldnames retirement test retain those active behaviors. This
changes only the proposal; no unapproved unit test is deleted.

A collection-only review of the proposed keep nodes (`20261031T203542Z`)
finds one obsolete identifier: the old mocked tinyconfig-order test was
removed by IMAGE `976cfd69e1` when the production recipe regression was
added. This is a stale TEST proposal entry, not a compiler/KVM failure. The
retained real Kconfig checks already cover the configuration behavior, and
the fresh-output recipe check is already retained. Removing only that
proposal row gives 205 pytest items plus 64 lit cases, or 269 proposed tests.
Actual unit-test deletion remains unapproved and has not started.

The corrected keep proposal validates in collection-only run
`20261031T203715Z`: every retained pytest ID collects and lit lists exactly
the selected 64 cases. This checks the proposed selection, not execution or
an achieved suite reduction. The collected map, current TODO row and review
candidate now consistently name 269 proposed host tests. The failed
collection and corrected rerun are both retained under their timestamped
`results/test-*` directories and in the central log/exit-status directory.

The post-repair full suite `20261031T204058Z` finishes with Make exit 2
in 1,635.77 seconds. Its pytest phase has two failures, 2,357 passes and
109 skips; lit has 360 passes, 197 unsupported cases and no failures.
The two captured host errors are the callback model missing the shared
cold-entry lookup/ftrace field after AOTDEMO `69d81c4f1`, and an old-collected
NO_CLASS helper stub with obsolete argument counts against the new kernel
checked-entry signature. LINK and VERIFIER receive the exact compiler errors
and rerun commands; generated failing C is retained under
`results/test-20261031T204058Z/host-failures/`. Fresh ABI, callback and current
compiler-pipeline controls are queued behind this run.

This full run is before cleanup. Its registered host total is 3,025, while
the approved-removal step is still absent. The earlier full run has different
source and cache state; its longer wall time is not a measured cleanup
speedup. The after-cleanup count and wall time remain pending approval.

The fresh NO_CLASS/INTEGER-union follow-up `20261031T205055Z` passes:
six current helper tests in 4.23 seconds and the existing marked native-ABI
KVM check in 45.17 seconds. The updated callback-ownership host model also
passes in 3.49 seconds (`20261031T205317Z`). These fresh runs clear both full-
suite host failures; the full run itself remains a failed historical result.
The actual tested checkout baseline is `e3ddc3fd2e53` with shared drafts,
not an isolated commit. The compiler default-stage and finite assembly
comparison follow-up remains queued under the same lock.

The COMPILER `0329f796ef` follow-up `20261031T210540Z` passes current
pipeline/cache controls and the actual production source-command control:
12 pytest items and four subtests in 8.90 seconds. The existing shared native-
sequence runner then rebuilds the C/LLVM fixture, emits fresh BPF/native
records, and compares actual trusted JIT execution with the original C in
KVM. Module load, complete-context/caller comparisons, missing-frame
rejection control and unload all return successful statuses. Raw evidence
is `results/test-20261031T210540Z/native-sequence/`. TEST uses its own input
and module directories and the existing producer/runner; no new pipeline or
report tool is added. The retained modified LLVM 18.1.3 producer and matching
predecessor guest remain this finite fixture's inputs, not a clean current-
kernel whole-rung claim. The actual run baseline is `e3ddc3fd2e53` with
shared drafts. This focused pass does not clear the incomplete rung compile
and boot checks.

All focused follow-ups to this full run now pass. The full-suite exit 2,
two old host-model errors and their failed generated inputs remain in the
record. IMAGE's complete source compile is still active; no completed rung
result is inferred from its running processes. The current 269-test keep
proposal remains unapproved, so no unit deletion or after-cleanup timing
is claimed.

LINK has committed the tested callback model as `4ad27a87c7`; the focused
passing receipt predates that publication and remains at its actual
`e3ddc3fd2e53` checkout baseline with the model draft present. No duplicate
check is run merely to change that recorded commit label.

LINK `e1e2ae1b86` then passes fresh Source-getter and descriptor-binding
host controls and the existing marked `constant_results` KVM test in
19.30 seconds (`20261031T212020Z`). The complete unoptimized configured
Source input requests every discovered holder of its changed member. The
receipt matches the requested graph and reports publication and restoration
for every copy, with expected version outputs and unchanged original
addresses/bytes. Actual verifier rejections and trusted verdicts remain
visible; this is not presented as all-verified execution.

The matching guest is the retained Linux 7.1.8 #62 component interface. This
stronger supplied-graph control supplements the earlier LIVEAOT runtime
workload and updates the runtime function row; it does not establish all
Linux definitions or replace the still-incomplete rung compile/boot checks.
No new test tool or parallel implementation is added. The standing agent
continues to watch main; keep-set deletion still requires approval.

The next follow-up `20261031T213017Z` passes both assembly-diagnostic
controls (0.61 seconds), the INTEGER-record-result lit control, and exact
complete bitcode/ELF equality. The diagnostic output ELF is identical to
TEST's actual native/JIT KVM object from `20261031T210540Z`, so no duplicate
assembly guest is run for that unchanged program.

Its ABI KVM attempt fails in 45.36 seconds with guest exit 7 at the driver's
selected-program lookup. All completed output rows pass, but the saved
driver contains newly added empty-union root labels without their matching
compiled-target literals; the BPF object contains those new symbols. The
fixture was being edited during this build, before `96f1abbe86` published
matched arrays and its static assertion. Actual generated objects and driver
are saved under `results/test-20261031T213017Z/failed-inputs/`; later source
is explicitly labelled separately. This does not establish an isolated
bitfield or empty-union implementation regression. TEST sends PCTX the exact
failure and locked rerun command and resumes it.

PCTX reruns the committed `96f1abbe86` fixture while keeping its later callx
drafts separate. The requested real KVM run exits 0 in 49.52 seconds, with
all positive outputs and negative controls passing. New bitfield and empty-
union entry/caller/callx routes normally verify and execute. All case checks
and the missing-program assertion remain. TEST retains that actual owner
execution and terminal status in `results/test-20261031T215004Z/` and the central
log directory; it does not run a competing duplicate guest. The verification
function row records this coherent pass and preserves the failed mixed
build. Per-rung compile/boot and unit cleanup remain incomplete.


The production-default direct Source entry follow-up `20261031T220641Z`
passes on both supplied images: native in 19.15 seconds and component-AOT
in 19.34 seconds. Its current host controls also pass (25 cases, 23.50
seconds). The changed Source entry uses the default Native ABI backend,
without an entry adapter. Selected output is 337, restored output is 37,
and the other result remains 49; publication/restoration preserve original
addresses and bytes. The inputs are LINK's prepared `direct-entry` set;
this is a component control, not full-source conversion of a rung.

The separate ABI arm fails in 27.26 seconds when the fixture module cannot
be inserted (`EINVAL`, status 22). The driver then returns 3 because the
device is absent; no BPF program executes. Actual generated inputs and the
module are preserved in `results/test-20261031T220641Z/failed-abi-inputs/`.
Uncommitted packed-input fixture additions were present while testing the
published callx step, and TEST used a different encoder from the one in
PCTX's published setup. Neither observation alone establishes the cause.
PCTX received the failure and exact locked rerun command and is repeating
the committed fixture with its declared matching inputs. The latest ABI
verdict remains failed pending that execution; the passing Source-entry
checks do not clear it.


PCTX's requested coherent callx rerun passes in 77.00 seconds, finishing at
22:16:33 UTC. It uses the committed `cd1cda9229` fixture, separates the later
packed-input additions, and selects the declared C4 native encoder. Module
and driver status are both zero. The positive outputs, sleepability and
callx-context rejection controls pass; the actual symbol-call and selected-
symbol entry/caller/callx routes normally verify and execute. Unproved live
variadic field tails remain honestly marked trusted. Missing-program and
module/program assertions remain intact.

TEST retains that actual execution as `results/test-20261031T221633Z/` and
central log/exit-status files. No duplicate guest is launched. The preceding
insertion failure remains recorded; because the successful setup changes
both fixture state and encoder, this rerun does not isolate its exact cause.
Verification is again passing for these bounded controls. Per-rung source
compile/boot and approved unit-test deletion remain unfinished.


COMPILER's published register-entry preservation change (`2ceb0948a2`,
follow-up baseline `c4072088c5`) passes six affected host checks in 1.03
seconds and the existing KVM check in 23.93 seconds (`20261031T221854Z`).
Both batch and standalone lifter controls retain the full original register
entry before projecting the C-callable view. The packaging control uses
current source; lifter controls use the producer's declared prepared tools.

The matching SECTION native #280 guest records actual upstream JIT errno 95
for the original register entry, which remains native in place. The trusted
compiled C caller/view exports, links and executes with output matching the
native C/assembly oracle, including the retained original assembly call.
This establishes source preservation and the compiled call-view behavior;
it does not establish JIT emission of the original register convention or
complete any source-rung check. Raw export verdicts and both executions are
retained under `results/test-20261031T221854Z/register-entry/`. No new unit
item, test tool, coverage report or full-suite run was added.


The primary source-verification function check passes on the current VERIFIER
#46 image in 43.28 seconds (`20261031T222222Z`, actual start 22:23:13 UTC
after acquiring the shared lock). The image SHA-256 is
`8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`.
Current production source extraction, default scope selection, lowering and
code generation produce the tested bodies. The untagged program fails normal
verification; the tagged program normally verifies and runs, returning 7,
matching the native producer/waiter workload. The runtime verifier record
also retains the required protocol-loop scope on the actual compiled member.
The saved build commands name the modified upstream backend actually used.

Raw commands, verifier logs and output remain under
`results/test-20261031T222222Z/source-verification/`; the central terminal
status is zero. The function table now records this primary check alongside
the earlier coherent ABI controls. It retains eight current function rows
without repeated historical summaries. This does not complete the active
rung source build or the missing rung AOT images. No full suite was replayed,
and no unit deletion is authorized yet.


The next pushed verifier step, `ab4245d59a`, passes TEST's packed-argument
follow-up `20261031T222546Z`. The declared repaired C4 encoder passes its
positive and wrong-convention checks (0.11 seconds); the INTEGER-record
layout lit control passes (0.21 seconds). The existing Native ABI function
check passes on the unchanged #46 guest in 50.78 seconds. Module and driver
exit zero; packed arguments before and after register exhaustion normally
verify and execute through entry, component caller and field-call routes.
Existing negative contract controls remain active. The raw log records the
actual encoder, backend and guest hashes, and the guest retains module kernel
diagnostics. No new host test item or KVM tool was added.

The KEEP proposal is refined without changing its 269-test size. Two cached
codegen-error copies (124 and -9) make the same call and assert the same
cleanup as the retained generic non-backend failure (1); the shared outcome
function sends all three through the same branch. They are replaced in the
proposal by the existing native metadata encoder test, which catches the
observed omitted packed-argument FUNC, and the existing native entry-context
checker test, which keeps checked indirect-call facts and helper restrictions.
This changes only the proposed KEEP set. Actual host tests remain intact
pending maintainer approval.


The refined KEEP set validates as `20261031T222731Z`: its native-context and
generic error guards pass (two cases, 0.44 seconds), all 205 proposed pytest
IDs collect (8.24 seconds), and lit lists the 64 proposed cases. Total remains
269. The review copy exactly matches the committed proposal. These are host
test items, not measurements of kernel functions; no actual tests have been
deleted and no after-cleanup full-run time exists.


COMPILER `1df5d15d52` then removes the superseded unprojected assembly-entry
copies. The design explicitly keeps functions written in assembly source
files native; original-register JIT emission is not a missing compiler work
item for that boundary. TEST's current follow-up `20261031T222839Z` passes
six host checks (0.99 seconds) and the existing KVM comparison (24.02
seconds). The production batch path projects the C-callable view, the real
upstream JIT still reports errno 95 for the original register entry, and the
trusted compiled C caller/view matches native execution and the direct native
assembly calls. No extra entry copy or forwarding call is needed.

The earlier `2ceb0948a2` preservation results remain historical tests of the
then-current code; their raw failures and passes are retained. They do not
make the removed copies part of the current design. The function table now
uses the current native-boundary result as its compiler supplement. All
runs in this follow-up have central terminal status zero. The active rung
source compile, missing rung AOT images and unapproved host cleanup remain
open, so these component passes do not establish completion of the full goal.


**Question.** Does the continuing live-replacement worker actually execute in
the selected scope, through publication and rollback?

**Setup.** TESTCLEAN `4481122551` started that worker before the selected cgroup
existed. The short foreground command joined the canary, but its continuing
worker stayed in the original scope. Saved real KVM entry bytes confirm the
gap in both runtime-view and AOT-view: the foreground saw the published
entry, while the background worker never did. The global AOT-entry worker
already saw the publication. This was a TEST evidence gap, introduced by that
test change; no product regression is established.

The existing function check now creates the cgroup first and moves the worker
into it before the first observation. The same process continues through all
phases. Worker records are retained by phase, every recorded result is checked,
and each phase must contain that phase's actual foreground entry bytes. Thus
the worker must observe the published entry and the restored entry, as well as
matching output. No unit or KVM item, runner or production mechanism is added.

The run uses the existing prepared LIVEAOT native #5 and AOT #6 images,
fixture, resident Linux-source bodies and image-link command under
`/workspaces/LIVEAOT-inputs`, four vCPUs and 2048 MiB per guest. Existing
BusyBox/virtio comparisons and every transaction-copy restoration assertion
remain. Initial scoped checks pass in 34.87 seconds; the final run also
validates every worker record file, including any captured during a phase
transition, and passes in 34.69 seconds. Both run through `make kvm-test`
with the existing `function_check` marker and shared lock.

| Final mode | Result | Continuing worker observation |
|---|---|---|
| Native oracle | Pass | Original entry and matching output throughout |
| Runtime view | Pass | Original, selected replacement, restored entry |
| AOT global entry | Pass | Original, selected replacement, restored entry |
| AOT view | Pass | Original, selected replacement, restored entry |

Raw older-scope findings, tested source, serial logs, worker records, entry
bytes and JUnit results are retained under `results/test-20261031T223554Z/`;
the first strengthened run is `results/test-20261031T223325Z/`. Central exit
status is zero for each. Docs and the function table now describe the stronger
scope check.

**Limits.** These are the retained prepared Linux-source components and image
interfaces. This is not full-source completion of a rung or a stress/lifetime
proof for every workload. Unit-test deletion and its after-cleanup timing still
require maintainer approval; the 269-test proposal is unchanged.

**Conclusion.** The selected component now stays under a continuing workload
that demonstrably sees publication and rollback on both image paths. The old
foreground-only scope evidence is preserved with its narrower meaning.


The next pushed changes are VERIFIER's captured ABI fixture (`cec98530ff`)
and LINK's private inline holder support (`2c6dc20a11`). Follow-up
`20261031T224034Z`, baseline `fe0986aacd`, passes the Source/table-publication
host controls (19 cases, 10.08 seconds) and variadic MEMORY layout lit control
(0.20 seconds). The complete direct Source holder transaction also passes on
the matching AOT image (20.67 seconds) and supplied native image (19.31
seconds). Every prepared member/caller/program pair matches its actual
receipt, including table-only callables; all copies publish/restore, version
outputs match, original addresses/bytes remain, and unload succeeds. Actual
normal verifier rejections and trusted allocations/ioctl paths remain visible.
This covers the supplied holder graph, with real configured Linux inline
allocation helpers; it is not full allocator or whole-kernel conversion.

The separate ABI run fails after module insertion in 50.40 seconds. Module
status is zero; driver status is 13. Its `compiled_mixed_callx` control normally
rejects with -13 instead of loading and reaching the expected link refusal.
The actual verifier reason is `callx Native symbol requires its ordinary
Native function contract`. Existing `symbol_call` and `symbol_choice` entries
also normally reject with that reason and execute in the trusted tier, which
would fail their required verified-tier assertion. New variadic MEMORY
argument/result outputs pass with the expected verified entries/direct
callers and trusted field-call routes. No assertion is weakened.

The collected fixture is retained coherently. Comparing its actual bytes
with published `cec98530ff` finds one later module edit: `native_symbol_echo`
uses a volatile local rather than the committed expression return. All other
captured C/header/Makefile inputs match that step. The matching patch, exact
fixture, driver, objects and module are saved under
`results/test-20261031T224034Z/failed-abi-inputs/`. This does not establish an
isolated committed regression or failure of collection-time capture. PCTX
received the errors and exact locked `test-coherent-fixture-rerun` command and
was resumed. The latest verification row remains failed pending that real
coherent rerun. The successful LINK native/AOT controls remain separate.

IMAGE's long production source command now has terminal status zero at
`results/test-image-function-rerun/aot/compile-01-minimal/0-status.json`.
Its next preparation command is active. Compiled-body loading has not run to
completion; the requested compile-to-load function remains incomplete.


PCTX completes the requested committed-fixture rerun at 22:45:07 UTC with
exit zero in 50.25 seconds. Later provider work is kept separate. The original
`compiled_mixed_callx` normally loads and then reaches its required link
refusal; the Native symbol entries again normally verify. Existing output,
context, sleepability, missing-target and negative controls pass. The new
variadic MEMORY entry/direct-caller paths verify; unproved field-call tails
retain their trusted tier. TEST retains that actual assigned execution at
`results/test-20261031T224507Z/`, including a central log and terminal status,
without another guest replay.

The earlier failing captured fixture and producer context remain saved.
Collection-time capture closes later byte reads; it does not select a
published source/tool step from a changing checkout. No committed semantic
regression is established. The verification function row returns to pass for
these controls, while compile-to-load and missing rung images stay incomplete.


VERIFIER publishes the separate provider repair in `971c43b24e`: a proved
bounded private scalar cell retains the ordinary Native call contract. Its
existing complete ABI function check passes in real KVM in 38.79 seconds on
the unchanged #46 image. The volatile-local provider now verifies through
Native/component/callx routes; mixed field-call publication still reaches
its required link refusal, and unsafe footprint and context controls remain.
The [call-boundary report](../../archive/experiments/verifier-call-boundary/analysis.md) records the
generic rule, source/producer identities and intermediate diagnostics.

TEST retains that actual VERIFIER execution and terminal status at
`results/test-20261031T224701Z/` and centrally, without a duplicate guest.
This is a provider memory-footprint fact under the existing Native-code
premises, not proof of its complete functional behavior, implicit execution
context or lifetime. Field-only live variadic tails remain trusted. The
failed pre-repair provider draft at `20261031T224034Z` and the successful
committed-baseline rerun at `20261031T224507Z` remain separate evidence.


The current KEEP proposal retains one more existing unit check for
`971c43b24e`'s Native provider footprint rule:
`test_native_provider_memory_contracts`. Its private-cell positives and
unsafe-access/escape negatives protect a producer fact used by the normally
verified Native-symbol calls. The check already passes in the running full
suite, and VERIFIER's focused run records it passing in 5.14 seconds.
This retains an existing test; no new test item is created.

The proposal is now 206 pytest items plus 64 lit cases, total 270. The earlier
269-item collection remains historical evidence; its items are unchanged,
with the newly retained node selected and passing in the current full run.
The review copy matches `keep.csv`, and the candidate remains the single
`TESTCLEAN-KEEP` row. Approval is still empty, so actual tests and the
pre-cleanup suite are unchanged. No whole-suite verdict is claimed while that
run is active.


VERIFIER's next published compiler rule, `4a37586526`, preserves a typed
pointer word beside named integer bitfields. Its existing complete ABI
function check passes in real KVM in 48.91 seconds on the matching #46 image.
Register and stack forms normally verify and execute through Native,
component and field-call routes. Scalar-address and NULL pointer carriers
reach the actual callx verifier and reject with -13; they are not executed.
Original row, missing-program, context and publication assertions remain.

TEST retains that actual execution as `results/test-20261031T231115Z/` with
central log/terminal status, without a duplicate guest. The pointer-first
layout is the guest check; reverse placement is a host ABI control. The
bitfield word is fully occupied, so this is not a new padding permission,
pointer-result lifetime rule or arbitrary pointer-union proof. A previously
queued invocation was cancelled before a test child started; only the
completed `kvm-final` execution supports this result. Full integration remains
active and its separate host-model/default-compiler failures stay recorded.


**Question.** Can a rung's compile/load result be reported separately from its
AOT build/boot result, while consuming the same compiled outputs and shared cache?

**Setup.** The existing `test_rung_source_compiles_and_loads` previously called
the boot check after every recipe command, so a build/boot failure also failed
A. The existing module now ends A after production compilation, preparation
and KVM load/export. B runs the same production image-build command and then
the existing matched native/AOT workload comparison. No new runner or build
pipeline is added. Future source recipes name `/workspaces/UNITS-inputs/compiler`
and `/var/tmp/ebpfos-source-cache`, using CPU-affinity workers. The completed
rung-1 compilation and in-flight outputs are retained rather than replayed.

| Check | Result |
|---|---|
| Existing orchestration unit | Pass: A consumes fresh command output without invoking boot; B builds from that output before its comparison. |
| Existing marker selection | Rung-1 A and B each collect their own single case through the existing Make/pytest marker. |
| Original matching rung-1 source object | Real trusted load succeeds; production AOT export fails ENOENT. Exact input/reproduction is retained under `results/test-20261031T234630Z/`. |
| Generic JIT repair, VERIFIER `39b8f604ff` | The same retained source object exports on repaired diagnostic kernel #47. See the [self-reference report](../aot/a3d/rung1/self-reference/analysis.md). |

The translated failure retains `BPF_PSEUDO_FUNC` with a relative self-reference;
the original object records the function-address relocation. The published
repair uses the stock subprogram fixup for singleton entries with that operand.
No function-specific bypass, error masking or verifier relaxation is introduced.

**Limits.** The #47 diagnostic is not the matching #32 rung cohort. A still
requires the complete matching load/export and B still requires its actual
full-source AOT boot. Successful subset loads and earlier startup smoke images
are not substituted. The updated command split has focused orchestration
validation; complete A/B results remain pending the matching-image repair.

**Conclusion.** The two required results now have separate tests and retained
inputs, with the UNITS cache selected for future source work. The next task is
the matching rung-1 JIT/export repair and full-source AOT boot; higher rungs wait.


## Current scoped-version and verification function checks, 2026-11-03

Question: does the existing component-AOT scoped-version function still select
different versions over shared data and restore both entries with current test
and libbpf code?

Setup: main `d056b2d0eb`, the retained component-AOT kernel #5, original prepared
AOTDEMO compiler/loader and lower filesystem, and current libbpf. The existing
`make kvm-test` selected only `test_per_scope_versions_on_aot_image` through
`function_check`, under the shared Makefile test lock. Available memory was
16 GiB before launch; the guest used its existing 2 GiB setting. Exact command,
inputs and status are under `results/test-20261103T183318Z/`; central log and
exit status are `/workspaces/.agent-state/full-test/20261103T183318Z.{log,rc}`.

| Check | Result | Evidence |
|---|---|---|
| Real KVM scoped selection and rollback | Pass, 30.8760 s | `scope-aot/versions.csv.gz`, `status.json` |
| Shared data and continuing readers | Pass | Same lower inode/device and page PFNs throughout all phases; separate container namespaces |
| Publication and restoration | Pass | Both `transaction-*.json.gz` receipts record successful `kernel_rule` publication and restoration; guest/controller exit zero |

Limits: this is a finite component-AOT mechanism check with retained prepared
compiler and loader inputs. It does not qualify current full-rung replacement,
shared-data layout evolution, or full runtime publication. The latest complete
Native2/AOT replacement attempt still failed at target binding before publication;
its later finite AOT5 control passed. LINK's latest full matching Native1 runtime
composition failed before its workload transaction, and its generic selected-member
repair passed the focused Native1 KVM export/execution control. These distinct
receipts are retained in `adopted-receipts.json` and the central function table;
the owner workstreams continue their full attempts.

Conclusion: scoped version selection, shared-page execution and rollback still
pass on the retained component AOT image. Full-rung runtime and replacement
acceptance remain open; neither finite control substitutes for them.

The independent existing `test_default_scope_compiler` also passes through
`make kvm-test` and the shared test lock at `213b544594` (83.3800 s). It uses
the current production compiler and libbpf with retained Native49: the untagged
program rejects, while native and the tagged verified program both return 7.
The test checks the actual verifier protocol-option log and caller metadata.
Available memory was 14 GiB before launch; the guest uses its existing 2 GiB.
Raw `results/test-20261103T184002Z/default-scope-compiler/` and central
`20261103T184002Z.{log,rc}` retain this finite source-protocol pass. It does
not establish full-image admission or broader lifetime contracts.

The completed rung2 A/B receipts were read from the lossless raw archive
`results/rung2-network.tar.gz` without rerunning Source or a guest. The complete
export, canonical A and B statuses are zero, and BusyBox, virtio, network and
console comparisons match. Small status/comparison extracts are retained under
`results/test-20261103T183318Z/rung2-archived-receipts/`; central
`20261103T184023Z.{log,rc}` records receipt adoption, not a new execution.

Latest owner receipts, November 3: LINK's full matching Native1 runtime
composition failed before runtime publication with an unregistered cross-unit
`DICompileUnit` (1638.8471 s). The shared scope-mapper repair `da31a7e417`
passes the existing production Native1 private-callee KVM export/execution
comparison (132.9630 s outer time, including the test-lock wait). Its setup,
question, results and limits are in the [owner's completed repair report](../aot/runtime-rungs/retained-components/analysis.md#cross-unit-inlined-debug-scopes-2026-11-03).
Full runtime parity and publication/restoration remain unproved.

IMAGE's matching Native37 feature-capture KVM passes (76.7270 s), and the
same previously failing assembly input passes unchanged with that sidecar
(0.1827 s host diagnostic). `cabc44d1c0` repairs omitted preparation input,
not a compiler rule; Source restarts on its original cache. Full rung4 A/B
remain pending. TEST adopted these actual receipts without duplicating the
owner jobs; the central function table retains their separate verdicts.

Fresh rung1 reproduction is tracked separately from retained Native49/AOT51.
REPRO's attempt006 Source failed after18274.1453 s when a queued scratch unit
was gone before worker retention; the remover is unknown. The [queued-input
repair](../aot/a3d/repro/queued-inputs/analysis.md) `115cf17438` passes host
controls, not a new full A. Attempt007's native build then failed after
1021.2067 s on Clang's `-.i` argument during empty-input BTF generation. The
[actual-command BTF replay](../aot/a3d/repro/btf-input/analysis.md) passes after
`fe5b39fee0`/kernel `edebd4e75c`; a full native/Source/A/B retry still needs
its terminal receipts. No current-rebuild pass or blame for scratch removal is
inferred. The historical pair's passing execution remains separately retained.


## RUNG2 handoff: matched-JIT rung3 export interruption, November 3

Question: does the complete refreshed rung3 Source cohort load and export in
real KVM using the matched JIT repair before another full AOT boot attempt?

Setup: the existing sole RUNG2 controller2013850 runs the production
`test_rung_source_compiles_and_loads[3]` recipe on retained Native36 Source,
prepared bodies and native oracle, using the matched export kernel under
`/workspaces/rung3-inputs/export-kernel-matched`. TEST starts no duplicate
Source, preparation or guest. Exact A command remains
`results/rung3-filesystems/full-source/A-recovery-command.json`.

| Check | Result | Evidence |
|---|---|---|
| Current batch012 real-KVM export | Exit1: `RuntimeError: run guest incomplete` | `compile-03-filesystems/verification-kvm-matched-jit/batch-012.log` under the owner raw root |
| Guest completion | Required completion marker absent; serial ends during encoded output | Original `batch-012/run-serial.log.gz`; retained tail and command below |
| Refreshed aggregate A and new B | Aggregate controller still active; no final manifest; no new B | Original A pass and AOT47 B failure remain separate |

RUNG2 rerun command: execute the exact argv in
`results/test-20261103T184002Z/rung3-batch012-failure/rerun-command.json`
through the existing exporter after preserving this failed attempt and
checking node memory. Its original command is also retained at
`/workspaces/rung3-inputs/image/full-export-matched-jit/batch-012/command.json`.
The complete A retry uses the existing `A-recovery-command.json`; neither
command was replayed by TEST.

Limits: the serial scan found no plain kernel panic or OOM message, and the
host OOM-kill counter was unchanged. Output is incomplete, so inner archived
loader diagnostics are not treated as known. No compiler/verifier/JIT refusal,
native exception, introduced regression commit or prior matching refreshed
pass is established. The original Native36 acceptance is retained, but the
export engine has changed. RUNG2 owns the input comparison and recovery.

Conclusion: refreshed A fails to complete because the actual batch guest
output is incomplete. This blocks a new full B verdict. TEST retains the
error and exact rerun through this commit record; the owner is still
processing later batches. Central `20261103T200131Z.{log,rc}` records the
completed batch failure, while `20261103T191516Z.log` follows the ongoing
aggregate. Small retained diagnostics are under
`results/test-20261103T184002Z/rung3-batch012-failure/`.

Terminal update: the sole full RUNG2 controller has now ended with exit1 in
12409.8423 s; its export stage exits1 in12391.4597 s. The remaining batches
finished, but batch012 remains the recorded transport failure. No final
manifest is published and B was not rerun. Central
`20261103T191516Z.{log,rc}` is now terminal1; `A-status.json` and
`export-status.json` are copied into the retained failure directory.
The earlier running state above records the initial handoff; recovery
remains with RUNG2 through `bb4fbfdef2`. TEST has no surviving test job.


## Current preparation: live replacement and scoped versions, November 3

Question: do the existing real KVM replacement and scoped-version functions
still work after LIVE's shared transaction-preparation change `94f3316f5c`?

Setup: main `ee5840b99f`, current `runtime.link.image.prepare` and tests,
through `make kvm-test` with `function_check` under the shared Makefile lock.
The replacement check reuses the unchanged historical control on the full
Native2 AOT5 image at `/workspaces/LIVEAOT-inputs/single-entry-table/aot.bzImage`
with its matching Native2 core observer and owning BusyBox/virtio workloads.
The scoped check uses the distinct retained component image at
`/workspaces/AOTDEMO-inputs/component-aot-fixed.bzImage`, its prepared compiler
and loader, and shared lower filesystem. These similarly numbered images are
different captures. Before the two runs, available memory was17 and14GiB;
each uses its existing2GiB guest setting. Exact commands, input recipes, raw
output and terminal statuses are retained in the run directories below.

| Function | Result | Raw evidence |
|---|---|---|
| AOT-entry replacement and rollback under the running workload | Pass,16.9912s | `results/test-20261103T201345Z/aot-entry/` |
| Different scoped versions over shared pages with continuing readers | Pass,26.6631s | `results/test-20261103T201547Z/scope-aot/` |

The replacement receipt records actual publication and restoration on the
resident targets; retired init loads remain unpublished. Entry observations,
results and owning workload outputs pass the existing assertions. Aggregate
receipt totals are not used to infer publication. Both scoped transactions
record successful `kernel_rule` publication/restoration; page identity and
selection/rollback observations pass. Central `20261103T201345Z.{log,rc}` and
`20261103T201547Z.{log,rc}` are terminal0.

Limits: these are finite mechanism regressions on retained controls, not a
complete current-producer replacement or source-copy completeness result.
The full Native2 replacement target-binding failure and full Native1 runtime
composition failure remain open. No new unit case or compiled-body selection
was introduced, and no active owner guest was duplicated.

Conclusion: current shared preparation preserves these real replacement,
rollback and per-scope mechanisms on their existing images. It does not
turn the incomplete full-producer checks into passes.

### RUNG2 capture diagnostic refinement

Diagnostic streaming decode of the retained batch012 serial frame recovers
complete `export.rc` (value0) and `kernel.log` members before tar reading
ends with unexpected EOF. The results-frame end and guest-completion marker
are absent. The exporter returned successfully before output capture failed;
this is not evidence of compiler/verifier/JIT rejection. The completed full
A command still exits1, and no complete archive, cache receipt or final
manifest is promoted from this diagnostic. RUNG2 should recover transport
using its existing exporter command; no new guest was started for this
analysis. Raw `results/test-20261103T184002Z/rung3-batch012-failure/partial-output-diagnostic/`
and the updated central failure logs retain the refinement. The transport
root cause and first introducing commit remain unestablished.


## REPRO handoff: later native-link interruption, November 3

Question: did the native retry after the BTF-command repair produce the
fresh kernel needed for ordinary-command Source/A/B?

Setup: read the existing `results/repro-rung1/native-command.json` and
`native.log`; no kernel build or guest is started by this observation.
The existing root log ends with `Terminated` while linking `vmlinux.o`,
and `native-status.json` is absent. A small terminal-tail copy is retained
in `results/test-20261103T203124Z/repro-native-link-tail.txt`.

| Check | Result |
|---|---|
| New native link completion | Not established; interrupted output |
| Numeric exit/signaller | Unrecorded/unknown |
| Fresh Source and A/B acceptance | No new completion receipt |

Limits: this does not identify who stopped the link, a new compiler bug, or
a failing KVM workload. The earlier focused BTF-command repair remains
qualified within its own scope. No numeric exit status is invented for
this later attempt.

Conclusion: fresh rung1 reproduction remains incomplete. REPRO owns the
ordinary native retry through the exact retained `native-command.json`;
TEST is not duplicating that build. The central function row now records
the interruption instead of implying a known active native command.


## Workspace eviction during rung3 recovery, November 3

Question: did TEST's existing `function_check` checkpoint recovery finish
before the Workspace replacement?

Setup: run `results/test-20261103T203124Z/` reused the exact matching
completed Source/preparation and successful batch checkpoints. The existing
serial capture window was extended to3600 seconds after retained batch012
showed exporter return0 but incomplete serial output. Memory preflight passed
with18GiB available. No compiler/kernel implementation or body set changed.

| Observation | Result |
|---|---|
| Original TEST terminal receipt | Absent; numeric process exit unrecorded |
| Old pod termination | Evicted for node ephemeral-storage pressure |
| Existing successful checkpoints | Retained and reused by the replacement continuation |
| Current full A/B | RUNG2 recovery active; no new acceptance yet |

RUNG2's event record `results/rung3-filesystems/full-source/workspace-eviction-20261103-recovery.json`
identifies the old/new pod and replacement start at21:26:44UTC. Its own
`A-post-eviction-owner.json` records owner12559 and the same TEST serial3600
recipe on the same retained Source, preparation, native oracle and matched
export engine. Its recorded launch preflight is27GiB. TEST follows that
existing guest rather than launching another.

Limits: no exit code is inferred for the original wrapper. The central
`20261103T203124Z.rc` explicitly contains `unknown`; the JSON status records
`returncode=null` and `interrupted_workspace_eviction`. A new process namespace
also reset its cgroup counters, so those counters are not compared across
the replacement to infer OOM. This interruption establishes no compiler,
verifier, JIT or new workload failure.

Conclusion: TEST's interrupted invocation did not complete. The real recovery
continues under RUNG2 with preserved inputs and checkpoints, and its actual
terminal A receipt remains required before B. The central
`20261103T214511Z.log` adopts that distinct current continuation.


## Complete matched-JIT rung3 loading recovers, November 3

Question: can the existing full rung3 production compile/load/export check
complete on its retained Source cohort after recovering the failed result
capture?

Setup: unchanged Native36 Source, prepared bodies and native oracle; the
matched frozen export engine and immutable compiler profile remain the same.
The original batch012 serial stream contained a complete exporter return0,
but ended before the archive/frame completion marker. Its engine lacks
`CONFIG_PROC_PAGE_MONITOR`, and the actual log records a failed RAM-export
open followed by serial framing. TEST used the existing serial mode with
the existing capture window extended1200->3600, and verified that the
completed Source/preparation checkpoint argv still matched.

The first TEST recovery was interrupted by the Workspace's ephemeral-storage
eviction and has an unknown process exit. RUNG2 then resumed that same
recipe and durable checkpoints in the replacement pod with27GiB available.
The completed continuation is distinct from the interrupted TEST invocation.
No new Source selection, compiler/kernel rule or output filter was added.

| Check | Result | Evidence |
|---|---|---|
| Full production A, with matching retained Source/preparation | Exit0,1515.8010s | `completed-recovery/A-status.json` |
| Complete production KVM export/finalization | Exit0,1499.2460s | `completed-recovery/export-status.json` |
| Retried batch012 | Complete guest1103.9760s; finish79.7356s | `completed-recovery/batch012-timing.json` |
| Final export manifest | Published | `/workspaces/rung3-inputs/image/full-export-matched-jit/manifest.json` |
| New complete B | Pending memory headroom | RUNG2 `B-matched-jit-memory-check.json` |

The small terminal receipts are retained under
`results/test-20261103T203124Z/completed-recovery/`. The adopted central
`20261103T214511Z.{log,rc}` is terminal0. Original failed and interrupted
receipts remain separate, including the original complete A1 and TEST rc
`unknown`; the successful guest does not rewrite them.

Limits: this reuses the completed matching Source compilation and preparation,
so it is not a new cold-build timing. Loading includes the pipeline's real
verified/trusted decisions; no all-verified claim or body-invocation proof
is made. Resource settings and Workspace replacement both changed between
attempts, so no isolated performance effect is attributed to a longer window.
AOT47 remains the last full B failure; no new B pass is inferred from A.

Conclusion: complete matched-JIT rung3 A now passes with a fully captured
export and final manifest. RUNG2's existing B command is next after the
maintainer's12GiB available-memory preflight. TEST follows that owner and
keeps the function table current without a second link or guest.

## Completed rung3 A/B and canonical TEST recipe, November 3

Question: does the recovered complete rung3 export produce an AOT image
whose cumulative workload output matches its own native oracle, and does
TEST's canonical recipe consume that passing chain?

Setup: RUNG2 commit `e3ec637463` retains Native36 source/oracle, the qualified
global-type UNITS compiler, matched export kernel/JIT, complete final manifest,
and production AOT50 image. TEST adopts those existing real KVM receipts; it
starts no duplicate Source, link or guest. Native and AOT run the same BusyBox,
virtio/block, TCP/Unix, filesystem and console workloads. The original frontend
plugin lost during eviction was restored from byte-identical retained input
before B; the first failed B remains recorded by RUNG2.

| Check | Result | Raw evidence |
|---|---|---|
| Complete rung3 production A / KVM export | Pass; exit0 / exit0 | `results/rung3-filesystems/full-source/A-status.json`, `compile-03-filesystems/4-status.json` |
| Production AOT50 link | Pass; exit0,183.9399s | `results/rung3-filesystems/full-source/link-03-filesystems/0-status.json` |
| Native36/AOT50 complete B | Pass; exit0,194.5924s; all stated output comparisons match | `results/rung3-filesystems/full-source/boot-03-filesystems/comparison.csv` |
| TEST canonical recipe alignment | Exact passing A commands, B commands/image and consumed boot fields | `results/test-20261103T203124Z/completed-recovery/canonical-config-review.json` |
| LINK completed-component continuation control | Pass matching Native1 export/native comparison; pytest146.11s | `results/link-runtime-takeover-20261103/resume/kvm-status.json`, `kvm.log` |
| LIVE pre-outline origin control | Pass matching Native7 helper export/native comparison; pytest43.06s | `results/live-source-origins/outlined-gap-kvm-status.json`, `outlined-gap-kvm.log` |

The canonical rung3 entry now names the actual immutable compiler, retained
extraction, preparation/binding, matched export engine, final manifest and
production image. Its timeout and memory are the settings of the passing
recovery. Explicit continuation must retain the original raw output directory
so the existing stage receipts can reuse completed preparation. TEST's central
`20261103T225350Z.{log,rc}` adopts full rung3 acceptance;
`20261103T220911Z.{log,rc}` and `20261103T225350Z-source-origins.{log,rc}`
retain the separate focused owner qualifications.

On November4, RUNG2 `c9fa26168d` starts a separate repaired cohort from
Native36 source with authoritative global-variable BTF and matched engine52.
Its inherited explicit provider list named retired old load inputs; that
input-copy attempt was intentionally terminated (A-15,514.6865s) before
Source. RUNG2 `e06dcd7117` replaces it with automatic provider derivation from
the fresh census cohort. The sole replacement owner812620 starts03:34:36 UTC.
This is not a compiler refusal or a replay of the original accepted image.

TEST aligns canonical rung3 with that actual active Source command, corrected
native inputs, durable repaired compiled/prepared directories, matched engine
and separate repaired image output. The owner template's `{work}` paths are
resolved to its existing durable build directory. The original published boot
recipe keeps the same native oracle and consumed workload fields; the test
selects the new AOT image explicitly. Original Native36/AOT50 artifacts remain
retained separately.

| Corrected-cohort check | Result | Evidence |
|---|---|---|
| Existing production protocol KVM on engine52 | Pass; outer66.5844s, pytest66.06s; untagged rejects, native and verified tagged return7 | `results/test-20261104T034136Z/receipt-summary.json` |
| Canonical Source/outputs/build/boot alignment | Matches active owner and fresh providers | `results/test-20261104T034345Z/canonical-adoption.json` |
| Existing recipe orchestration host control | Pass; outer1.6660s, pytest1.06s | Same run's `status.json`, central log/rc0 |
| Complete corrected A3/B3 | Pending under the sole RUNG2 owner | `results/rung3-filesystems/verified-drop/rebuild/` |

The real engine52 guest version, current compiler commands and loader outputs
are retained at `20261104T034136Z.{log,rc}` and its raw directory. That finite
verification control is not complete repaired A/B acceptance. TEST starts no
duplicate Source, kernel link or full export. Continue using the owner's
rebuild result directory so existing stage receipts can reuse completed work.

Limits: retained Source/preparation and resumed successful export batches are
reused; these are not fresh cold-build timings. Verified/trusted loading is
the pipeline's real decision, not an all-verified claim. The stated workloads
do not execute every body. Rung4's IMAGE-owned journal resume and LINK's full
matching Native1 runtime composition still lack complete acceptance. Finite
replacement and shared-page per-scope passes remain distinct from full-producer
publication, restoration and layout evolution.

Conclusion: original complete rung3 A/B passes on Native36/AOT50 remain
retained. TEST's canonical recipe now follows the separate corrected cohort;
its complete A3/B3 remain pending. Failed, interrupted and finite-control
results stay distinct from both cohorts.

The existing recipe/retry diagnostic initially stopped in global fixture
setup because the replacement Workspace lacked Clang AST headers (exit3,
`20261103T224734Z`). Installing the declared matching `libclang-18-dev` package
restored that prerequisite. The unchanged existing check then passed
(pytest0.23s; outer161.9290s including cold fixture builds), central
`20261103T225255Z.{log,rc}` exit0. This is host orchestration validation; the
actual complete A/B receipts above supply the KVM evidence. No compiler
regression is inferred from the missing development package.

## Current origin-preparation replacement and scope checks, November 3

Question: after `e4e3683b17` preserves pre-outline source-ownership gaps in
`runtime/link/image.py`, do the existing real replacement and per-scope
mechanisms still publish, run their workloads and roll back?

Setup: TEST runs the existing `function_check` items through `make kvm-test`,
sequentially under the shared Makefile test lock, with current checkout
`771d19d07d`. Live replacement uses the retained full AOT5 control image
`LIVEAOT-inputs/single-entry-table/aot.bzImage`, its historical prepared source
bodies and matching Native2 core observer. The distinct scope control uses
`AOTDEMO-inputs/component-aot-fixed.bzImage` and its matching ELF/compiler/loader
and lower ext4 image. Both images happen to identify as build5; they are
different products. The preflights recorded14GiB and18GiB available; no guest
was started during the earlier memory shortage. Original commands and
environment are retained in each run's `command.json`.

| Existing real KVM function check | Result | Evidence |
|---|---|---|
| `test_source_live_replace[aot-entry]` | Pass; outer16.1998s, pytest15.20s | `results/test-20261103T230426Z/` |
| `test_per_scope_versions_on_aot_image` | Pass; outer44.4093s, pytest43.72s | `results/test-20261103T230515Z/` |
| `test_source_live_replace[runtime-view]` and `[aot-view]` with cgroup-disabled entry pair | Fail before publication; outer32.1619s | `results/test-20261103T231058Z/input-failure.json` |
| Same scoped modes with retained cgroup-capable native/AOT pair | Pass; outer34.0662s, pytest31.41s combined | `results/test-20261103T231414Z/` |

The runtime/AOT scoped follow-up initially reused the entry-only Native2/AOT5
configuration. Both real guests failed before publication when creating
`/sys/fs/cgroup`; the captured native configuration disables `CGROUPS`. This
is TEST's input-selection error, with no changed compiler/verifier commit
identified. The exact error, configuration flags and rerun command receipt
remain in `results/test-20261103T231058Z/input-failure.json`. No product code or test assertion was
changed to make the retry pass.

The corrected follow-up uses the original cgroup-capable LIVEAOT native/AOT
images (historically Native5/AOT6), with their original observer and loader.
Both existing scoped items pass. The continuing selected worker sees original,
replacement and restored entry bytes, the unselected peer stays native, and
the real kernel-rule publication/restoration and workloads match. TEST retains
`live-scoped-control.json` and the separate `live-entry-control.json` under
`/workspaces/TEST-inputs`; these reusable inputs select different captured
cohorts. The native/AOT scoped result is a finite mechanism check, not the
complete current Native1 runtime or Native2 producer. Central
`20261103T231058Z.{log,rc}` remains failed2; `20261103T231414Z.{log,rc}` is0.

The live workload continues through before/during/restored phases with equal
BusyBox and virtio results. Actual per-copy load receipts show resident
`hex_to_bin` and startup-IDT entry publication/restoration; retired init-only
loads remain unpublished. `receipt-summary.json` extracts those load receipts
without using the old aggregate entry totals. The scope check keeps containers
on shared lower-file pages while selecting different versions, observes their
continuing readers, restores the actual kernel-rule publications, and checks
BPF cleanup. Guest staging is retired by the existing runner. Central logs
and terminal `.rc` files use the same two run timestamps. The function table
was updated after each completed check.

Limits: these are retained-input mechanism checks using current preparation
and test code. They do not complete the current full producer, establish all
copy origins, or exercise layout evolution. Trusted loads remain trusted.
Rung4 Source46554 and LINK's matching Native1 full composition still have no
terminal acceptance receipt; neither job was duplicated or interrupted.
Timings describe these functional checks and are not a performance comparison.

Conclusion: current origin-preparation code preserves the real entry, scoped
replacement and per-scope KVM control behaviors. Full-rung A/B and full-producer runtime/live acceptance remain
separate open results.

## Canonical rung4 follows the active durable recovery, November 3

Question: does TEST's canonical rung4 check select IMAGE's current durable
Source, matching export engine and final-image chain rather than the older
compiler and temporary output recipe?

Setup: IMAGE `c97c39b15b` records the sole Source46554 journal resume over
Native37 source/oracle inputs, the qualified immutable global-type UNITS
profile, and matching export engine43. Its real Native37 feature capture
already passed; the unchanged retained assembly input then emitted with the
sidecar restored. TEST aligns only its rung4 data to that active recipe and
keeps the existing owner running.

| Check | Result | Evidence |
|---|---|---|
| Source command versus active journal resume | Equal; durable existing output path, original cache and `--reemit-codegen` | `results/test-20261103T233254Z/canonical-adoption.json` |
| B commands/image and consumed boot fields versus IMAGE recipe | Equal; native oracle and all configured workloads retained | `results/test-20261103T232700Z/rung4-candidate-review.json` |
| Existing recipe/retry orchestration host control | Pass; pytest9.73s, outer10.1342s | `results/test-20261103T233254Z/status.json` |
| Existing Native37 machine-feature KVM preparation | Pass; exit0 | `results/rung4-isolation/full-source/features-status.json` |
| Current Native37 workload and console oracle | Guest pass; host collector exits1 after completion | `results/test-20261103T233842Z/adoption.json` |
| Complete rung4 A/B | Pending; Source still active | `results/rung4-isolation/full-source/` |

The old canonical entry selected the earlier compiler/exporter, generic TEST
outputs and the original native image as exporter. It now names the active
global-type profile, existing compiled/prepared directories, matched engine,
final manifest and production image. The existing native/AOT workload fields
are unchanged. Continue with the original raw output directory so successful
stage receipts remain reusable. The focused host item needs no global compiler
fixtures; it runs unchanged through pytest with `--noconftest` under the shared
test lock. Central `20261103T233254Z.{log,rc}` is terminal0.

IMAGE `55b2cce43d` subsequently records a fresh current Native37 KVM oracle:
BusyBox, block, TCP/Unix, filesystems, isolation and the expected console stream
all pass. The command then exits1 in the native-only comparison collector:
`IndexError: list index out of range` at `image_workloads.py`'s `rows[0]`.
This invocation supplies `aot_images={}` through an existing uncommitted
multi-image draft. The CSV assumption dates to `9aee26115a2`; there is no
preceding passing native-only baseline or identified breaking production
commit. The first observed invocation belongs to IMAGE. Existing two-arm
AOT comparisons have comparison rows and remain a separate check.

TEST retains the complete host failure and the actual successful guest
receipts at `results/test-20261103T233842Z/`, with central
`20261103T233842Z.{log,rc}` terminal1. The exact rerun command is retained in
`rerun.txt` and `native-oracle-command.json` there. The failure is handed to
IMAGE through its workstream record; no foreign workload-runner draft is changed
and no duplicate native guest or Source is launched by TEST.

On November4, IMAGE `02dc7045e0` lands the qualified read-only cache
provider and starts the sole corrected Source owner614915 at02:22:07 UTC.
TEST now adopts that exact `env EBPFOS_WK_CACHE_POLICY=read-only` Source
command, with `native-global-vars.vmlinux` and no backend-only re-emission.
The original source modules, UNITS profile, shared cache and durable output
chain stay in the same cohort. Census consumes that actual durable compiled
output; binding and export consume its durable prepared output. The owner
raw template's transient `{work}` paths are resolved to those directories.

The canonical AOT build also adopts the owner's explicit global-VAR
`MAKEFLAGS`, equal to the successful engine-build environment. Published
boot inputs equal every consumed field in the owner workload recipe. No
other rung or baseline config changes. These data checks are retained in
`results/test-20261104T022541Z/canonical-adoption.json`. The existing recipe
orchestration item passes again after this change (outer1.2639s, pytest0.74s),
central `20261104T022541Z.{log,rc}` terminal0. The actual corrected engine44
protocol KVM pass at020909Z and the owner's read-only cache KVM control remain
separate qualifications; no complete corrected A4 or B4 pass is inferred.

TEST starts no duplicate Source or kernel build. Continue the existing
`results/rung4-isolation/full-source` result directory so completed stage
receipts can be reused after the active owner finishes. Source owner614915
is still active at this adoption; fresh lowering, complete export and B
remain pending.

Limits: this is recipe alignment and preparation qualification. It is not a
new compiled-body load, AOT boot or complete rung4 result. No Source, link or
guest was duplicated. IMAGE's full A/B and LINK's full Native1 runtime remain
active without terminal acceptance receipts. Frozen earlier passing rung
cohorts and current finite live/scope controls remain separate.

Conclusion: TEST's canonical rung4 recipe now follows the actual current
recovery inputs. Complete A/B remains pending and will be updated only from
its real terminal KVM receipts.

## Current production verification after shared compiler/verifier updates, November 3

Question: after `c12b1f3236` changes the shared assembly/write-footprint code,
does the current source compiler still produce a protocol-tagged program
that the real verifier accepts and executes like native?

Setup: TEST runs the existing `test_default_scope_compiler` through
`make kvm-test` and `function_check`, under the shared test lock. Current
checkout `cf395c702e` builds source extraction, lowering and BPF code generation
from the current files; the guest is retained Native49. The existing fixture
compares the native producer/waiter with its compiled program and retains the
actual verifier log and runtime-scope mapping. The rerun preflight records
15GiB available; each guest uses2GiB.

| Check | Result | Evidence |
|---|---|---|
| First invocation | Fails during pytest scratch setup, before a guest; TEST's parent directory was absent | `results/test-20261103T234237Z/status.json` |
| Same existing KVM item after parent creation | Pass; outer191.3248s, pytest190.28s including current tool builds | `results/test-20261103T234333Z/status.json` |
| Same item on VABI argument-result candidate kernel after `333ade69fc` | Pass; outer53.7386s, pytest53.42s | `results/test-20261103T235408Z/receipt-summary.json` |
| Current checkout after enclosing source-argument inference `d21e827f75` | Pass; outer132.3123s, pytest131.22s including tool rebuild | `results/test-20261104T000220Z/receipt-summary.json` |
| Later VABI returned-subobject candidate `c63427644c`, kernel `b9f8b0f379` | Owner real KVM argument-result control passes27.42s; expected accepted executions and negative refusals | TEST receipt adoption `results/test-20261104T010542Z/receipt-summary.json`; original focused guest output retained |
| Current production protocol check on the later VABI returned-subobject candidate | Pass; outer52.0433s, pytest46.34s; untagged rejects, native and verified tagged return7 | `results/test-20261104T012824Z/receipt-summary.json`, central log/rc0 |
| Current production protocol check on corrected matched Native37 export engine44 | Pass; outer8.8007s, pytest8.40s; untagged rejects, native and verified tagged return7 | `results/test-20261104T020909Z/receipt-summary.json`, central log/rc0 |
| Current production protocol after logical Boolean return emission `904a17fd5e` | Pass; outer125.7362s, pytest123.78s; untagged rejects, native and verified tagged return7 | `results/test-20261104T032042Z/receipt-summary.json`, central log/rc0 |
| Existing focused Boolean-result KVM control with that same current producer | Pass; outer42.3825s, pytest41.94s; accepted programs execute with logical results0/1 | `results/test-20261104T032542Z/receipt-summary.json`, central log/rc0 |
| Existing orchestration control for the unapplied corrected rung4 recipe | Pass; outer0.5143s, pytest0.23s; host only | `results/test-20261104T020139Z/host-recipe-status.json` |
| Untagged compiled program | Rejected by the actual verifier | `default-scope-compiler/run/results.csv.gz` |
| Native and accepted verified program | Both return7 | `results/test-20261103T234333Z/receipt-summary.json` |
| Function/caller protocol option mapping | Existing assertions pass | `default-scope-compiler/run/tagged.verifier.gz` |

The setup failure is TEST-owned and remains terminal2 at central
`20261103T234237Z.{log,rc}`. No product code, kernel, fixture or assertion was
changed to fix it: TEST recreated its private scratch parent. The actual KVM
retry is terminal0 at central `20261103T234333Z.{log,rc}`. The function table
now records that completed current-source verification result.

After VABI `333ade69fc` and shared Boolean-witness `5ad61d133c` landed, TEST
also runs the same existing function check on the prepared VABI candidate
`/workspaces/vabi-inputs/return-2026-11-03/after.bzImage`. Its published kernel
implementation is `24aa2544afaef02ed26423131d099904ef644b19`; the owner's input
record explicitly retains peer kernel edits, so this names the actual prepared
image rather than claiming a clean-commit reconstruction. Current source tools
again reject the untagged program, accept and execute the verified program,
and match native return7 with the expected protocol mapping. Central
`20261103T235408Z.{log,rc}` is0. This is a regression smoke for the existing
verification function, separate from VABI's published argument-result fixture
qualification. Different tool rebuilds, kernels and shared-host windows prevent
a performance comparison between these functional-check timings.

The November4 current-checkout follow-up includes VPOINTER `d21e827f75`'s
source-argument inference. The same existing KVM function item rebuilds the
current compiler tools on checkout `d5834564fb` and passes again on the
prepared VABI candidate: untagged loading rejects, native and verified tagged
execution return7, and caller/function protocol mapping holds. Central
`20261104T000220Z.{log,rc}` is0. This is not an enclosing-pointer class result.
The separate full host/lit regression at `20261104T000557Z.log` ended2
in the host phase; its recovered epoch inputs and attributed metadata-assertion
failures are documented below. Lit was not reached by that command.

TEST also inspects the completed later VABI returned-subobject candidate
argument-result KVM receipts without duplicating the guest. The real accepted
programs execute with expected returns2/7, invalid contracts reject -13, and
the guest launch succeeds. Its prepared kernel includes the peer edits recorded
in the owner config; this is a finite-control result, not full class or rung
completion. Central `20261104T010542Z.{log,rc}` records that receipt adoption.

The later TEST replay uses current checkout `38d0384ee6` and the prepared
returned-subobject kernel `/workspaces/vabi-inputs/return-subobject-2026-11-03/after.bzImage`
(VABI `c63427644c`, kernel `b9f8b0f379`). It waits while available memory is
below12GiB and starts after a fresh13GiB preflight. The existing production
source-protocol check passes: untagged loading refuses, native and verified
tagged execution both return7, and optionE/caller mappings hold. The owner
config records peer edits in this prepared image; this is not a clean-commit
kernel reconstruction. Separate TREE `33f94b281b` frontend qualification
retains identical replay bitcode and actual native Linux sort/ctype KVM
execution; that native control does not establish eBPF load or AOT acceptance.
Small owner observations are retained beside the new TEST receipt, without
duplicating the original rung4 Source or runtime composition.

IMAGE then rebuilds its matched Native37 export engine from the frozen
source/configuration with the published native-entry `953da4cd20` and global-VAR
BTF `f71bc1cf9` route. The sole owner build exits0 in540.2982s and produces
engine44. TEST runs the same existing marked KVM function check against that
actual new image with current compiler tools at checkout `04a09fa46e`.
Untagged loading refuses, native and verified tagged execution return7, and
the protocol/caller assertions pass. The raw guest version, command, build
receipt and loader results identify the tested frozen-source/overlay engine;
this is not the current main kernel or complete rung4 acceptance.

TEST also prepares an unapplied rung4 recipe candidate using corrected native
BTF, fresh lowering instead of backend-only re-emission, and the new engine.
Its existing host orchestration control passes. The candidate remains under
`results/test-20261104T020139Z/rung4-candidate.json`, with the original source
modules, shared cache and output chain retained. Canonical adoption still
needs alignment with IMAGE's actual fresh Source command; TEST starts no
duplicate Source, link or full export. Corrected whole-rung A/B remain pending.

After VABI `904a17fd5e` changes common BPF codegen to materialize logical
Boolean results, TEST integrates the upstream daily report while preserving
shared edits and checks current checkout `010b30eb90`. The existing marked
production protocol KVM item rebuilds the changed current producer and passes
on the retained VABI `b9f8b0f379` image: untagged loading refuses, native and
verified tagged execution return7, and protocol/caller mappings hold.

TEST then takes that actual producer path from the completed build commands
and runs the existing focused Boolean-result case through `make kvm-test`.
The actual verifier accepts its programs; execution produces the required
logical0/1 values without run errors. Both jobs check available memory before
starting and finish under the existing shared test lock. Exact commands,
producer, guest version, loader CSVs and compiler artifacts remain in their
raw directories. The prepared kernel still has the peer-edit context recorded
in the VABI report; no new clean kernel reconstruction is claimed.

These are finite current-code qualifications. TEST does not replay VABI's
class population or run the measurement command. The active rung4 Source
still names its frozen qualified producer; TEST does not replace that producer
or credit its pending whole-rung A/B with this newer codegen change.

Limits: this is the existing finite source-protocol control. It is not a
class-specific RMW write-authority proof, a complete rung load, or an
all-verified kernel claim. The full rung jobs keep their recorded frozen
compiler snapshots; no duplicate Source or AOT boot is started.

Conclusion: current production source tools retain the protocol rejection,
verified load and native-equivalent execution behavior on the real guest.

## Cross-module host regression and recovered epoch inputs, November 4

Question: after the source-compiler and verifier ABI updates, does the retained
host/lit suite still run, and which actual causes explain its failures?

Setup: one `make test` runs from the shared checkout, under the Makefile's
existing lock, following the real current-source KVM verification pass. This
is a working-tree regression, not a clean frozen-source proof. The documented
`RT_COMPONENT_EPOCH_INPUTS` directory existed but was empty. TEST reconstructs
the actual current library and original pre-epoch library from runtime commit
`85862476d829be3e3f4dff7674a5c18ee9d1740f`, with historical SDK
`dd63794408383f2a271afeaceff0c5d4d4438e72`, through their existing
`build_library()` functions. Original native descriptor objects come from
`component_epoch_versions.bpf.c`, with and without `CALLBACKS`. No mock library,
runtime implementation change or test deletion is used.

| Check | Result | Evidence |
|---|---|---|
| Full `make test` | Host phase fails; lit not reached; outer1892.3709s | `results/test-20261104T000557Z/` and central log/rc2 |
| Original epoch input state | Required libraries absent | `epoch-input-state.json` in that run |
| Initial historical SDK reconstruction | Stops before preparation: missing original `scripts/bpf_doc.py` | `results/test-20261104T001734Z/` |
| Same SDK with its original helper restored | Real current/old libraries and original descriptors retained | `results/test-20261104T001953Z/` |
| Existing focused epoch host cases | Pass; outer14.9033s, pytest5.86s | `results/test-20261104T004357Z/` |
| Global-write, NULL-result and typed-readonly harnesses | Reproduce SIGABRT on their stripped-IR text assertions | `results/test-20261104T004010Z/` |
| Same production passes, shared header before `bb86fb9528` | Stripped IR remains equal | `results/test-20261104T004840Z/` |
| Current shared header | Text differs only through `ebpfos.source.scopes`; removing that metadata restores equality | Same matched diagnostic, saved IR/diffs and `failure-summary.json` |
| Separate locked `make compiler-test` after14GiB preflight | Fails repeated scope-loop preparation; outer339.4910s | `results/test-20261104T010616Z/`, central log/rc2, failed input copied before scratch retirement |
| Same scope implementation with shared header before `bb86fb9528` | Initial and repeated E preparation succeed; current retained input/tool replay rejects3 | `results/test-20261104T011315Z/commands.json` and `failure-summary.json`; diagnostic15.8510s |

The epoch failures are missing-input errors, not runtime regressions; the
remover or introducing commit is unknown. The restored durable bundle remains
at `/workspaces/TEST-inputs/testcut-epoch-host`. These host checks open real
ELF descriptors and libraries; their native placeholders are never executed.

The other failures share LIVE commit `bb86fb9528`: `rebaseDebugSubprogram()`
now preserves ordinary source owners as non-debug function metadata. LLVM's
`StripDebugInfo()` leaves it in the cloned module, so comparisons of the whole
printed module are no longer comparisons of executable code alone. The
matched diagnostic changes only that shared header in its before arm and
retains the failing fixture bitcode. The current production source is left
untouched. The failure and exact focused rerun are handed to LIVE through the
commit/workstream record so its fix can preserve both provenance and the executable
invariant.

The separately completed lit phase finds a related production preparation
regression: repeated E preparation refuses the unchanged original native source
with `existing loop contract does not match native source: observed`. The
complete failed input and tool command are retained. A matched build changes
only `debug_linkage.h` to its version before LIVE `bb86fb9528`: initial and
repeated preparation then succeed. The current retained tool/input replay
rejects3. This is not merely a harness assertion: source-origin metadata now
changes the complete-module native-progress comparison. LIVE receives the
exact failure and focused lit rerun through this commit and its workstream record.
Any repair must preserve source ownership and native-progress binding. TEST
changes neither production code nor the unit assertion.

Limits: the full `make test` run failed before lit; its separate lit follow-up
also failed as recorded above. Its optional native
encoder/word-memory inputs were not configured. The matched IR and epoch
checks are host diagnostics, not KVM migration or whole-rung results. Actual
KVM verification remains passed at `20261104T000220Z`; rung4 and full Native1
runtime still have no terminal acceptance receipts. No full-suite pass is
claimed, and no foreign source or test draft is overwritten.

Conclusion: the missing epoch preparation is recovered and its focused cases
pass. The remaining host assertion failures are attributed to source-origin
metadata retention in LIVE's shared helper and remain assigned to that workstream.

## Full Native2/AOT5 live transaction lost before result export, November 4

Question: does the corrected complete Native2/AOT5 transaction finish
publication, running workloads and rollback in the actual AOT image?

Setup: LIVE dispatches the existing
`test_source_live_replace[aot-entry]` once at00:03:47 UTC on November4,
using the retained full AOT5, matching Native2 observer and qualified loader,
typed catalog and complete packed publication plan. Preparation records
head `6bb039b476`; the test uses the shared checkout, without a clean frozen
source claim. The guest has16GiB RAM and the recorded launch preflight has
19GiB available. TEST adopts terminal owner receipts and starts no duplicate
transaction. The exact config and owner inputs remain at
`results/live-scope/native2/corrected-live-inputs.json` and
`corrected-live-before.json`.

| Check | Result | Evidence |
|---|---|---|
| Corrected complete preparation | Pass;1763.8068s | Owner `corrected-final-retry-status.json` |
| Existing full AOT-entry KVM test | Fail; `run guest incomplete`, pytest4981.57s; terminal1 at01:27:02 UTC | Owner `corrected-full.log`, `corrected-full-rc.txt`, `corrected-full-end.txt` |
| VM supervisor | Exit-9; no completed RAM export | Owner `corrected-full/aot-entry/fast-export-status.json` |
| Memory pressure evidence | Workspace OOM counter increases; node log names a Workspace QEMU victim in the same terminal interval | Same arm's `node-oom-identity.json` and `node-oom-extract.txt` |
| Publication, workload completion and restoration | Unknown; deciding transaction export absent | No `RT_COMPONENT_COMPLETE` or transaction result is available |

TEST retains the small terminal records and exact focused rerun command at
`results/test-20261104T014020Z/failure-summary.json`; central
`20261104T014020Z.{log,rc}` records this failed owner-check adoption with rc1.
The native oracle remains in the owner's original directory. This failure is
handed to LIVE as the full-transaction input owner through the commit and
preserved workstream message. No production code is changed by TEST.

Limits: the node log matches the current Workspace container, and the VM
supervisor independently records SIGKILL in the same interval. The original
container-to-host PID mapping was not retained. No causal compiler/verifier
change, previous passing complete cohort, body admission result or breaking
code commit is established. Earlier finite replacement and scope controls
remain separate passes. The earlier target-binding ENOENT is a distinct
historical failed attempt; lost export does not establish whether this attempt
reached or cleared it.

Conclusion: the completed physical attempt fails to deliver acceptance because
the VM dies before exporting its result. Full publication and rollback remain
unproved; LIVE owns recovery using the retained inputs and a fresh resource
check. This is an infrastructure failure, not evidence for a native exception
or a verifier refusal.

## Direct block-input baseline on the retained rung1 pair, November 4

Question: does the existing native/AOT syscall baseline still run and match
through the aligned direct block-input transport introduced by LIVE51e6e7d055?

Setup: use the retained full Native49/AOT51 pair, a 2 GiB guest per arm and
the existing static `runtime/measure/low_level_workload.c` syscall workload.
Its old WK executable path is missing; the original source rebuilds with
`cc -O2 -static` into `/workspaces/TEST-inputs/build/low-level`. The remover
is unknown. The canonical performance recipe now uses that durable binary,
these block-capable images and `block_inputs:true`. The existing
`make kvm-test` function check runs under the shared Makefile lock, after a
fresh 12 GiB memory preflight. No timing threshold is applied. The existing focused host control
`test_timing_does_not_hide_output_mismatch` also passes (pytest1.23s;
outer5.2884s), guarding functional comparison independently of elapsed time.

| Check | Result | Evidence |
|---|---|---|
| First transport setup | Fail: native guest incomplete; SECTION kernel has CONFIG_BLOCK unset | `results/test-20261104T040227Z/receipt-summary.json`,188.3338s |
| Qualified native/AOT retry | Pass; functional syscall output matches and both guests finish | `results/test-20261104T040706Z/receipt-summary.json`,59.9752s; pytest57.88s |
| Native elapsed syscall workload | 1739227ns | Same run's `aot/performance/timings.csv` |
| AOT elapsed syscall workload | 2046333ns | Same timing file; no performance pass threshold |

The first failure belongs to TEST's forced transport configuration, before
archive extraction or workloads. It identifies no compiler or transport
regression. The retry uses the previously qualified virtio-block pair and
keeps the first raw serial/error and rerun command. Central logs and exit
receipts use the same timestamps. Own scratch is removed after each terminal
result; durable workload and small guest receipts remain.

Limits: this is one timing sample per image on a shared host, with a small
input archive. It establishes functional baseline execution, not an attributed
performance change, full-payload memory reduction or full AOT5 replacement.

Conclusion: the existing baseline passes with the direct input stream on
the qualified rung1 pair. The canonical setup is reproducible again; the
full rung3/rung4 and runtime/live transaction owners retain their separate
pending acceptance checks. LIVE2904af5c26's shared provider-index change also
has its existing constant-pool KVM receipt adopted at040510Z (40.1731s,
native/JIT output agreement); this does not qualify TypeRecovery reuse.

## Existing large-guest launch rule, November 4

Question: does the existing QEMU launch path recheck the maintainer's memory
minimum after staging, while preserving smaller guest behavior?

Setup: LIVE published853d085bc9 in the existing `tools/kvm_guest` module.
It reads initial RAM from the real QEMU argv passed by GuestProcess and
the fresh exec launcher, including nested retained commands. Initial RAM
over8GiB requires12GiB available; smaller guests keep6GiB. TEST changes
no product code, foreign `needs_guest_memory` draft or running owner job.
The focused host lifecycle test uses the shared working tree with those
foreign drafts declared. A separate host diagnostic uses the exact published
module, the existing controlled-MemAvailable technique and a marker executable
in place of QEMU; it allocates no guest RAM. LIVE's existing real512MiB
AOT5 poweroff receipt supplies the KVM execution qualification.

| Check | Result | Raw evidence |
|---|---|---|
| Existing focused lifecycle host test | Pass;4.3383s outer,3.94s pytest | `results/test-20261104T041418Z/status.json` |
| Published warm launcher,16GiB command | Waits at11GiB for longer than its guest timeout; starts at12GiB | `results/test-20261104T041507Z/status.json`; host diagnostic only |
| Published warm launcher,2GiB command | Starts at6GiB without requiring12GiB | Same host diagnostic;2.8836s complete |
| Existing real small-guest KVM | Pass; poweroff0, ready observed, no forced reclamation;9.299s guest lifecycle | Same run's `owner-kvm-receipt.json`; owner outer18.6775s |

The01:26:54 UTC node global OOM killed the earlier Workspace QEMU; the
full Native2/AOT5 supervisor records-9 without a transaction result.
The04:01:30 UTC node global OOM instead names `source-units-fr`, host
PID4130004, anonRSS7660332KiB in the same Workspace container. It is not
the current LIVE QEMU893367. Its source lane and causal code commit are
unknown; infrastructure SIGKILL supplies no compiler or verifier rejection.
The exact later node extract and receipt are retained at
`results/test-20261104T041418Z/node-oom-followup.{txt,json}` and the owner's
`results/live-scope/native2/corrected-direct-full/aot-entry/`. TEST observes
pytest836993 and QEMU893367 stopped intact; it sends no signal.

Limits: controlled host launch diagnostics are not real large-QEMU execution.
The real KVM receipt covers the existing small guest. A launch-time reading
cannot guarantee memory throughout shared work, and neither check completes
full-image publication or rollback. Own diagnostic scratch is cleaned.

Conclusion: published main contains the requested existing-path repair;
threshold and warm-launch checks pass without a blanket12GiB small-guest
requirement. No duplicate edit, new full guest or change to preserved jobs
is needed. The central function table keeps both OOM victims and the pending
full transaction distinct.

## Current nullable-result protocol execution, November 4

Question: does the production source protocol still verify and execute after
VABI428eb08062, and do nullable input-relative results preserve their caller
capabilities on the qualified kernel?

Setup: run the existing source-protocol function check through `make kvm-test`
on `/workspaces/vabi-inputs/return-nullable-2026-11-04/after.bzImage`, then
run the existing focused nullable-result KVM item using the exact current
producer recorded by that first check. The retained kernel is e8dbdd6d1
with the common peer edits declared in the VABI config; the shared test and
compiler working tree is not claimed to be a clean source snapshot. Guests
use 2 GiB, fresh preflights report 19/18 GiB available, and the shared Makefile
lock serializes the checks. Frozen active rung3/rung4 producers are untouched.

| Check | Result | Raw evidence |
|---|---|---|
| Production source protocol | Pass;30.1820s outer,29.34s pytest | `results/test-20261104T041916Z/receipt-summary.json` |
| Untagged and tagged behavior | Untagged rejects; native and verified tagged execution both return7; runtime scope mappings hold | Same receipt and retained verifier log |
| Nullable borrowed-result execution | Pass;26.4118s outer,25.68s pytest; accepted input/NULL alternatives return7/8 | `results/test-20261104T042030Z/receipt-summary.json` |
| Capability refusal controls | Origin, displacement, conflicting contracts, unchecked NULL, write authority, bounds and unsupported interior result retain refusals | Same run's candidate verifier logs |
| Explicit-RAM resource follow-up | Existing real small-guest poweroff passes4.8019s; owner receipt adopted without duplicate guest | `results/test-20261104T042111Z/owner-receipt.json`, LIVE23316668c5 |

Central logs and exit receipts use the same timestamps. Deciding emitted
bitcode/objects remain in each TEST run's compiled-control directory; own
completed scratch is removed. No new unit test is added.

Limits: these are finite protocol and execution controls, not a full-source
AOT cohort, a verifier proof, a class replay or a measurement. The shared
image contains declared peer kernel context. Original rungs1-3 complete A/B
passes remain retained; corrected rung3, rung4, full Native1 runtime and
Native2/AOT5 live acceptance still await their existing owners' terminal
receipts. Per-scope and baseline controls keep their earlier passing scope.

Conclusion: current production protocol and nullable capability behavior pass
on the qualified image. No new failing test needs a workstream handoff, and no
full job, producer policy or another workstream's inputs are changed.

## Shared packager input refresh, November 4

Question: can current rung preparation consume the published source-object
interface through the shared retained packaging tool?

Setup: LIVE2904af5c26 already supplies `--source-objects` through the census.
RUNG2 preflight finds that the retained Nov1 executable lacks that option.
RUNG2 7e5dfbbdfc rebuilds the existing census_unit.cpp implementation,
qualifies it on fresh HPET Source output, and refreshes the existing
`/workspaces/rung2-inputs/build/census-unit` path. The exact prior executable
is retained. TEST confirms that both canonical rung3 and rung4 census commands
already consume this shared path; neither recipe nor Source/compiler profile
changes. TEST adopts that owner's load receipt without duplicating its guest.

| Check | Result | Evidence |
|---|---|---|
| Fresh Source HPET packaging with source-object support | Pass;3.0878s | Owner `packager-current-host-status.json` |
| Qualified unchanged BPF v4 backend emission | Pass;0.0602s | Owner `packager-current-codegen-status.json` |
| Actual matched-engine load/export | Pass;29.1296s; HPET and retained PCI/no-op/scalar controls load verified without load errors | Owner `packager-current-kvm/run/objects/loads.csv.gz` |
| Canonical rung3/rung4 input path | Both already name the refreshed shared packager | TEST adoption's `owner-receipt.json` |

Owner raw data is under
`results/rung3-filesystems/verified-drop/rebuild/`. TEST's central adoption
and raw summary use 20261104T043801Z. The actual guest is matched Native52, with
its full version retained in the summary. This fixes an executable/input
mismatch after a published interface change; it adds no compiler exception,
new implementation or per-function production rule.

Lower-rung follow-up: the retained canonical rung1/rung2 executables also
reject the current interface with exit2 and legacy usage. The exact commands
and errors are retained at043801Z/older-packager-diagnostics.json; central
045329Z records the failed host input diagnosis. This follows the published
LIVE2904af5c26 caller-interface change, not a verifier or backend regression.

The existing source-constant-pool fixture now honors the existing
`SECTION_CENSUS_COMPILER` selector, using the deployed executable when supplied
and retaining its current-source build default otherwise. TEST qualifies that
exact shared packager with the unchanged BPF v4 backend and retained Native49
and Native42 images. Each workload exports and links the compiled body, retires
preparation scratch, and compares native/JIT results against original local
constant data. After both passes, canonical rung1/rung2 preparation paths are
aligned to the shared tool. Source profiles, backends and accepted images stay
as recorded; no archived full result is relabelled as a new complete run.

| Lower-rung and collection check | Result | Evidence |
|---|---|---|
| Shared packager on Native49 | Pass;56.3597s outer,53.61s pytest; native/JIT results agree | `results/test-20261104T044302Z/receipt-summary.json` |
| First Native42 invocation | Fails during collection before guest; unrelated uncommitted canary literal contains raw NUL | `results/test-20261104T044852Z/collection-diagnosis.json` |
| Focused Native42 invocation | Pass;74.1674s outer,50.21s pytest; native/JIT results agree | `results/test-20261104T045449Z/receipt-summary.json` |
| Existing recipe host control | Pass;1.3321s outer,0.68s pytest | `results/test-20261104T045805Z/status.json` |
| Broad function-check collection after external draft repair | Pass without ignores;2.2235s; no guest execution | `results/test-20261104T050034Z/status.json` |
| Current retained component-AOT per-scope KVM | Pass;97.6938s outer,96.61s pytest; shared data, concurrent versions and physical publication/restoration hold | `results/test-20261104T050147Z/receipt-summary.json` |

The committed canary file parses. TEST saves the failing draft and committed
version and sends a preserved custodian message, without overwriting the draft
or inventing a breaking commit. The focused Native42 retry excludes only that
unrelated file from collection; it does not close the broader failure. The
draft is subsequently repaired without a TEST edit, and broad collection plus
real per-scope KVM pass. The failed receipt and later resolution remain.

Fresh memory preflights and exact images are in the execution commands. Own
completed scratch is cleaned; deciding source, emitted objects and guest
exports remain. The existing test fixture is extended; no test node is added.

Limits: the HPET control verifies loads/exports without invoking that body;
the lower-image controls execute their own source-constant-pool body. None
establishes complete regenerated A1/B1, A2/B2 or A3/B3. The engine52 control does not establish full A4
on its distinct matched engine44. Full Source and acceptance jobs remain
with their existing owners; original complete A/B passes remain separate.
No measurement or new unit test is added.

Conclusion: canonical rung1-4 preparation has its qualified shared executable,
and the canonical paths already consume it. The function table records this
input change and finite load evidence while keeping complete acceptance pending.

Separate owner-receipt intake at `results/test-20261104T051522Z/owner-receipts.json`
records full Native1 composition exit1 after21582.9344s: component22 was
SIGKILLed, then its already-running successor was deliberately retired.
The kill cause and a breaking code commit are not established by cumulative
OOM counters. [LINK's existing report](../aot/runtime-rungs/retained-components/analysis.md#recheck-available-memory-for-each-actual-component-compile-2026-11-04)
records the exact command/error and its resource-path repair. Matching Native1
private-callee KVM passes117.3136s; complete runtime publication/restoration
remains open. [KOPS's existing report](../../archive/experiments/koperation/2026-11-04/analysis.md#step-3a-retain-original-runtime-patch-dependencies-2026-11-04)
and the same intake retain its real Source boot-capture KVM pass32.8879s,
with native/compiled reader agreement and normal verifier prototype checks.
TEST adopts those controls without duplicate guests or measurement claims.

## Full direct-input Native2/AOT5 retry loses its VM, November 4

Question: does the unchanged complete transaction finish publication, running
workloads and rollback with the qualified direct-input transport?

Setup: LIVE retries the existing aot-entry test at03:43:05 UTC on the same
full Native2/AOT5 image, complete packed plan and typed catalog, with16GiB
guest RAM. The original launcher uses the earlier6GiB minimum; the later
large-guest repair cannot retroactively change that executed process. LIVE
holds and resumes only its confirmed own processes, with17GiB available at
the04:13:52 resume. TEST adopts terminal receipts and launches no duplicate.

| Check | Result | Evidence |
|---|---|---|
| Full existing aot-entry test | Fail1; run guest incomplete;3888.49s; ends04:47:58 UTC | Owner `returncode.txt`, `pytest.log`, `end.txt` |
| VM supervisor | Exit-9; guest did not complete RAM export | Owner `aot-entry/fast-export-status.json` |
| Node resource event | Global OOM04:47:51 names a matching Workspace QEMU in the terminal window | Owner `aot-entry/node-oom-0447.json` and extract |
| Publication, workload completion and restoration | Unknown; terminal transaction export absent | No transaction/owner workload receipt produced |

The owner source is `results/live-scope/native2/corrected-direct-full/`.
TEST retains its small deciding records and exact rerun/env at
`results/test-20261104T052346Z/failure-summary.json`; central 20261104T052346Z.log/.rc1
records the failed receipt adoption. LIVE5a74459d26 is the existing owner
failure report; no compiler code change is attributed by TEST.

Limits: the saved node cgroup, guest size, terminal window and independent
supervisor support the attribution; no exact container/host NSpid mapping
was saved before death. The earlier01:26 QEMU loss,04:01 source-worker OOM
and Native1 component-linker SIGKILL are distinct events. Resource holds
preserve process/input state but do not reserve later memory. The finite
direct-input and per-scope controls do not prove full-payload completion.

Conclusion: this physical full attempt fails before deciding transaction
export. Its kernel/source images and complete inputs remain preserved;
full publication and rollback remain unproved. LIVE owns its next resource
candidate, unexecuted at the report; TEST keeps the function table failed
and starts no competing full job.

## Borrowed-void kernel and declared oracle resources, November 4

Question: does the current production source protocol run on the new borrowed-
void kernel, and do its existing execution controls and declared native-oracle
resource path retain their functional results?

Setup: VABI1ba1fa749d pins candidate kernel cd2c6ce33 with its declared shared
peer context. TEST runs the existing production source-protocol function check
through make kvm-test on its retained image, using current extraction/codegen
(including KOPS dependency retention). Fresh memory preflight is19GiB. The
existing owner borrowed, nullable and Boolean KVM checks already exercise
accepted execution and refusal controls on that image, so TEST adopts their
receipts. LIVE28a2016c09 forwards the declared runtime memory/backing options
to the existing native and replacement arms; TEST adopts its real untraced
Native2 oracle without launching a duplicate large guest.

| Check | Result | Evidence |
|---|---|---|
| Current production source protocol | Pass;167.5668s outer,155.64s pytest | `results/test-20261104T053700Z/receipt-summary.json` |
| Protocol behavior | Untagged rejects, native/verified tagged both return7; runtime scope mappings hold | Same receipt and verifier log |
| Existing borrowed/nullable/Boolean execution checks | Pass;93.68s pytest; expected executions and negative refusals retain their results | `results/test-20261104T053926Z/owner-receipts.json` |
| Native2 declared-resource oracle | Pass;17.07s untraced; BusyBox/virtio/observer checks retain original clock checks | Same adoption; owner `shared-ram-native-oracle-untraced/` |

Central logs and exit receipts use the recorded run timestamps. Raw guest
output and emitted controls remain retained; own completed scratch is removed.

Limits: the kernel's before/after contexts include peer differences; these
checks are not a matched header-only comparison or verifier proof. The native
oracle establishes a resource class and workload result, not complete input
loading, replacement publication or peak memory. The traced diagnostic oracle
failed its TSC contract and receives no workload credit. No class replay,
whole-image verified growth, frozen-rung producer swap or measurement follows.

Conclusion: current production protocol and accepted execution behavior pass
on the qualified borrowed-void image, and the declared native resource path
has a real passing oracle. Full Native1 and Native2/AOT5 failed attempts keep
their failed scope; corrected full rung3/rung4 acceptance remains pending.

## Current integration after narrow-write footprint query, November 4

Question: does the shared lowering interface still support production
extraction/code generation, verified loading and execution after ADMIT9fbfdf3f2c?

Setup: TEST runs the existing production source-protocol KVM function check
through make kvm-test using current tools and the retained qualified
cd2c6ce33 image with its declared shared context. The Source profiles of the
active full rung jobs are untouched. Fresh preflight records19GiB available;
the existing shared Makefile lock serializes the check.

| Check | Result | Evidence |
|---|---|---|
| Current production protocol integration | Pass;33.4157s outer,32.39s pytest | `results/test-20261104T060137Z/receipt-summary.json` |
| Program behavior | Untagged rejects; native and verified tagged return7; runtime scope mappings hold | Same raw receipt and verifier log |
| Existing unsafe load controls from the owner | Expected invalid-register, uninitialized-register and stack-write refusals retained on fixed Native48; no unsafe execution | Same run's `owner-refusal-receipts.json` |

The new optional query is checked by the owner's existing source/footprint
controls; TEST's integration fixture does not itself exercise that narrow
authority path. [The owner report](../usecases/uc2-agent-self-change/real-bugs/w-narrow/analysis.md)
retains its controlled original-code authority inputs and the separate fixed-
image comparisons. No current-main W/kernel composition, class replay,
verified share or defect-catching result is inferred here.

Limits: this is a finite integration control on the named kernel, not a
verifier proof or complete rung A/B. Own scratch is cleaned after retaining
deciding source, emitted objects and guest output. Full Source and transaction
jobs remain with their existing owners and retain their pending/failed scope.

Conclusion: current production compile/load/run integration passes; the
owner's refusal controls remain distinct bounded evidence. No new failure
needs a workstream handoff from this run.

## Default per-scope workload after probe iteration controls, November 4

Question: does the existing default container-version check retain its real
behavior after PLTac4bcf3072 parameterizes the shared probe's checked workload?

Setup: TEST runs the existing per-scope function check through make kvm-test
on the retained matching component AOT image and BTF, using its matching
legacy linker and default workload settings. The new optional iteration and
linker overrides are unset. Fresh preflight reports19GiB available. The
existing shared Makefile lock serializes the KVM run.

| Check | Result | Evidence |
|---|---|---|
| Existing default per-scope KVM | Pass;68.6587s outer,67.63s pytest | `results/test-20261104T060927Z/receipt-summary.json` |
| Requested checked workload | Reported checked work equals the requested default; readers continue through every phase | Same run's versions.csv.gz |
| Scope and shared data | Independent selected container versions retain shared lower pages/PFNs and handles | Original function-check assertions pass |
| Physical publication and rollback | kernel_rule publishes and restores both scope transactions; normal verifier assertions and BPF cleanup pass | Retained transaction receipts |

Limits: this is the current route's retained component artifact and default
workload. It is not a stock/current/PLT timing comparison, expanded prototype
cost/stress acceptance, complete Source cohort or full-image replacement.
The owner's paired stress controls remain separately recorded in the PLT
experiment. Own completed scratch is cleaned; raw outputs remain retained.

Conclusion: the parameterized probe preserves the existing default real
per-scope function check. No new failure requires a workstream handoff.

## Current paired workload and production preparation qualification, November 4

Question: do current paired workload, callback-input and retained-IR pool
changes preserve actual compile/load/run and differential KVM behavior?

Setup: TEST runs the existing checks through make kvm-test and its shared
Makefile lock. CODEGEN11bac35204 now supports named AOT arms and rotating
workloads. The existing performance function check honors its recipe's
cycles and arm names while retaining the one-cycle default. Its qualification
uses the retained Native49/AOT51 images, block-backed workload inputs and
virtio console. Both named AOT labels intentionally use the same AOT51 image.
Current callback integration uses the retained cd2c6ce33 kernel; shared pool
preparation uses the qualified shared census executable and declared global-
type backend on Native49. Fresh preflights satisfy the maintainer memory rule.

| Check | Result | Evidence |
|---|---|---|
| Focused paired-runner host controls | Pass;5.2691s | central20261104T062133Z.log and raw host-status.json |
| Named AOT arms and rotated workload KVM | Pass;64.3437s outer,63.58s pytest | results/test-20261104T062210Z/receipt-summary.json |
| Canonical single-AOT baseline KVM | Pass;23.5864s outer,23.13s pytest | results/test-20261104T062718Z/receipt-summary.json |
| Current production compile/load/run after VABI657161a60d | Pass;57.3353s outer,56.02s pytest | results/test-20261104T062314Z/receipt-summary.json |
| Retained-IR pool preparation after LIVE180ec63583 | Pass;53.8348s outer,52.89s pytest | results/test-20261104T062558Z/receipt-summary.json |

The paired run compares stdout, stderr and console bytes with native. Exact
CRLF console output shows first/second order in the initial cycle and
second/first order in the next for every arm. Timing rows are retained without
a threshold. The canonical single-AOT route remains supported. The first
TEST KVM selection at062133Z skipped because TEST supplied the recipe instead
of pytest's directory argument mapping; it receives no KVM credit. The
corrected062210Z run uses the proper mapping and really boots its guests.

Production protocol extraction/codegen, normal verified loading and execution
pass: untagged refuses, native and tagged return7, and function/caller/runtime
scope mappings hold. This fixture does not exercise mandatory callbacks.
The owner's separate actual callback controls on the common E9 kernel are
load-only: a real symbol at the mandatory interface and optional NULL verify,
while mandatory NULL and data-pointer casts refuse. Their raw log is recorded
in owner-callback-receipts.json; no callback execution is inferred.

Pool preparation exercises interruption after real pool emission, checks that
the last complete objects survive, and retries from retained LLVM without
compiled.o backups. Actual export and native/JIT scalar results then agree.

Limits: these are finite integration and harness qualifications. Identical
named AOT arms do not establish a compiler delta; shared-host timing does not
establish an improvement. No complete regenerated rung A/B, full runtime
publication, full-image replacement or current-main kernel result is inferred.
The same corrected rung3/rung4, runtime and full shared-RAM replacement owners
remain active without terminal receipts at the saved observation. Their
existing failures and retained passes remain separate in the function table.

Conclusion: the changed shared paths pass their real KVM controls. The existing
baseline check now exercises configured repeated/named arms without adding a
host test item or a second runner. No new product failure needs a workstream handoff.
All completed TEST scratch is retired; deciding inputs and raw output remain
under the run directories. TESTCUT retains ownership of unit cleanup.

## Retained rung workloads and experimental task versions, November 4

Question: do the retained rung1/2 full-image workloads still agree with native
through the changed shared runner, and does the newly published task-version
function check pass on its matching prepared inputs?

Setup: TEST reuses existing make kvm-test/function_check items under the shared
Makefile lock. The current runner is qualified with Native49/AOT51 and
Native42/AOT45 and their original BusyBox, console, block and network recipes.
The raw function config explicitly omits AOT build commands: no Source producer
or kernel link is repeated. Actual guest versions are retained in the receipts.
PLT3454f2f9e5 supplies the existing experimental task-entry check, matching PLT
AOT image, controller, fixture module and verified BPF bodies under
/workspaces/plt-inputs/thread-control. Fresh memory preflights satisfy the
operator rule; own scratch stays under the workstream allowance.

| Check | Result | Evidence |
|---|---|---|
| Retained rung1 B workloads | Pass; Native49/AOT51 BusyBox, virtio console/block agree | results/test-20261104T063438Z/receipt-summary.json |
| Retained rung2 B workloads | Pass; Native42/AOT45 also agrees for virtio-net, TCP and Unix sockets | Same combined run;71.7395s outer,71.26s pytest |
| Experimental task-entry KVM | Pass;20.2480s outer,19.89s pytest | results/test-20261104T063626Z/receipt-summary.json |

Both rung pairs emit exactly EBPFOS-VIRTIO-CONSOLE on the captured virtio
console. Functional stdout/stderr comparisons pass. The task check validates
independent thread choices through switch/rollback and resume boundaries,
default non-task behavior in softirq/kthread contexts, and retirement of the
verified JIT replacements after detach. Module insertion, controller execution
and unload succeed; the test's kernel-warning assertions pass.

Limits: retained-image workload execution does not establish regenerated
Source acceptance or a fresh production link. The experimental task protocol
is distinct from production architecture, complete-image replacement and the
prototype's remaining cost/in-flight-retirement criteria. No class counts,
performance improvement or whole-image verification result is inferred.
The current full rung3/rung4, Native1 runtime and shared-RAM replacement owners
remain active without terminal receipts at the saved observation. No duplicate
full job is started. Progress-only RUNG2fe04659916 changes no production path.

The function table also corrects stale commit/time cells from the already
retained command receipts, keeping their newer evidence and scope intact.
This metadata correction triggers no unchanged test replay. All completed
TEST scratch is retired; raw deciding output and input recipes remain.

Conclusion: current retained rung workloads and the new experimental task
check pass. No product failure needs a causal-commit handoff. Fresh full
acceptance remains pending with the existing owners; TESTCUT owns unit cleanup.

## Retained filesystem boot and derived-input retirement, November 4

Question: does the current shared runner preserve the retained full rung3
filesystem workloads, and do downstream export/execution survive LIVE4ffe393659
retiring derived inputs after their final consumers?

Setup: TEST runs the existing make kvm-test/function_check rung3 B item with
the retained Native36/AOT50 pair and its original cumulative workload recipe.
The raw function config explicitly omits AOT build commands, leaving the
corrected full Source owner untouched. The preparation check uses the existing
source-pool KVM fixture on Native49, shared census executable and declared
global-type backend. Its existing host resume diagnostic also runs. Shared
Makefile locking serializes checks; fresh memory preflights satisfy the
operator rule. Raw command records declare exact inputs and their scope.

| Check | Result | Evidence |
|---|---|---|
| Retained rung3 current-runner B workloads | Pass;115.4635s outer,112.39s pytest | results/test-20261104T064248Z/receipt-summary.json |
| Existing stage-resume diagnostic | Pass;31.32s pytest,50.0831s outer including lock/startup | results/test-20261104T064430Z/host-status.json |
| Source-pool export and native/JIT execution after retirement | Pass;49.68s pytest; combined host/KVM outer100.3476s | Same run's receipt-summary.json |

The retained Native36/AOT50 guests agree for BusyBox, virtio console/block,
virtio-net/TCP/Unix and ext4/overlay/proc/sysfs workloads. Both emit exactly
EBPFOS-VIRTIO-CONSOLE on the captured virtio console. Guest versions and all
functional comparisons are retained with raw output.

The resume diagnostic preserves inputs when pool preparation fails and
resumes completed stages without replaying them. The actual KVM fixture then
retires consumed source/load IR, reconstructs downstream export plans, exports
the compiled bodies and executes them. Native and compiled scalar results
agree. Host diagnostics alone do not receive execution credit.

Limits: the retained B replay does not produce a fresh Source cohort or invoke
the production image linker. The source-pool fixture is a finite lifecycle and
execution check, not complete regenerated A/B, a new whole-image result or a
verification-share measurement. The same corrected rung3/rung4, Native1
runtime and full shared-RAM replacement owners remain live without terminal
receipts at the saved observation. Their prior failures and retained passes
remain separate in the function table; no duplicate full producer starts.

Conclusion: the changed shared paths pass the relevant real KVM checks. No
new product failure needs a causal-commit handoff. Deciding raw output and
recipes remain retained; all completed TEST scratch is cleaned. TESTCUT keeps
ownership of host-unit cleanup.

## Fork workload publication regression and forward repair, November 4

Question: does CODEGEN261e73cb3b's fork-through-child-first-syscall workload
survive publication, and do the repaired workload and current compiler protocol
run correctly on their declared KVM images?

Setup: TEST captures the exact published972de5dc29 workload source and the
separate current staged source, builds them into its existing durable build
directory, and runs the existing make kvm-test/function_check performance item
against retained Native49/AOT51. No foreign source or index edits are made.
KOPS publishes fa178d4ad9 while the latter run executes; its workload source is
identical to the tested staged snapshot. The existing source/image member-
layout diagnostic tests the layout-neutral KOperation option in both directions
and retains refusal for a real layout change. Current protocol integration
also runs on the owner's KOperation-enabled E9 kernel. Fresh memory preflights
satisfy the maintainer rule and the shared Makefile lock serializes checks.

| Check | Result | Evidence |
|---|---|---|
| Exact published972de5dc29 fork workload | Fail; native workload2, launch1, AOT never reached;41.4276s outer,34.27s pytest | results/test-20261104T070011Z/failure-summary.json |
| Restored fork workload, identical to owner repairfa178d4ad9 | Pass;39.35s pytest; combined host/KVM outer51.2467s | results/test-20261104T070226Z/receipt-summary.json |
| Existing KOperation layout diagnostic | Pass;11.2860s outer | Same run's host-status.json |
| Current compile/load/run on KOperation-enabled E9 image | Pass;86.0702s outer,82.95s pytest | results/test-20261104T070535Z/receipt-summary.json |

Causal handoff: the immediate parent261e73cb3b implements the mode;
KOPS972de5dc29 removes it and its companion CODEGEN records through a stale
private-index publication. The exact removed source really fails inside the
native KVM guest when passed fork-syscall-cost. This is a workload publication
regression, not a compiler/verifier refusal or native exception. The causal
commit, error, captured source, build recipe and exact rerun are retained in
the failure receipt and this TEST commit record for KOPS. Owner correction
fa178d4ad9 restores the source and records forward-only;7c37986e09 acknowledges
the publication cause. The independently tested restored source matches that
published correction. No duplicate owner runner or source repair is started.
The recurrence is merged into the existing shared-checkout lesson.

The repaired native/AOT workloads agree on stable functional output, including
the child's first-syscall identity and timing assertions. Both timing windows
are retained without a threshold or speedup claim. Current protocol integration
on the enabled E9 image retains the untagged refusal, native and verified tagged
return7, and function/caller/runtime scope mapping assertions.

Limits: the kernel is the owner's declared E9 image and peer context, not a
new current-main full build. The generic protocol fixture does not establish
KOperation instruction-class semantics; the layout host diagnostic is not an
execution proof. No E9 class totals or verification shares are reported.
Retained workload timing is not a compiler improvement or complete Source
acceptance. The corrected rung3/rung4, Native1 runtime and shared-RAM replacement
owners remain active without terminal receipts at the saved observation.
Their old failures and retained passes remain separate in the function table.

Conclusion: the observed publication failure is causally identified and the
owner's forward repair passes actual native/AOT KVM execution. The enabled-
kernel integration also passes. All completed TEST scratch is cleaned; raw
receipts, source snapshots and durable workload inputs remain retained.
TESTCUT retains ownership of unit cleanup.

## Same-input Native1 runtime retry terminal intake, November 4

Question: does LINK's full Native1 retry complete after the existing
per-component memory prerequisite, using its unchanged retained inputs?

Setup: TEST adopts LINKd19a9db1e1's terminal receipts from the sole runtime
controller1119525 and frozen Native1/Source/catalog/tools. TEST launches no
new composition or runtime guest. The original command and failure remain
under resource-20261104T072455; the raw TEST intake retains their exact bytes.

| Check | Result | Evidence |
|---|---|---|
| Full same-input runtime retry | Fails; parent1 after8333.9482s, component24 linker SIGKILL | results/test-20261104T074744Z/failure-summary.json |
| Retained results and owner cleanup | Earlier interrupted component22/23 complete; original failure saved before exact successor25 retirement; own scratch absent | Owner successor-retirement.json and cleanup.json |
| Complete runtime KVM publication/parity/restoration | Not reached | No completed plan or execution receipt |

The retry waits through low memory before actual component starts, but a
start-time sample does not reserve memory against later allocations. The
cgroup OOM-kill counter increases without an available per-victim kernel record.
Preserve SIGKILL and the memory observation separately; neither identifies a
breaking compiler/verifier/JIT commit or justifies a native exception. The
successor's deliberate SIGTERM is separate from the original linker SIGKILL.

Limits: this is terminal preparation evidence, not a new KVM run or a
verification-class result. Earlier finite KVM controls stay passing within
their stated scope; the full runtime function remains failed to complete.
LINK already owns the original error and cleanup. This TEST commit record
carries the exact rerun and causal limits; no duplicate runtime producer is
started while the existing rung4 A check continues.

Conclusion: the full runtime retry still fails before publication. Completed
results remain reusable by LINK, and the function table now reflects the
terminal owner result. The distinct rung3, rung4 and LIVE jobs are preserved.

## Workspace OOM interruption of rung4 A and retained recoveries, November 4

Question: did TEST's sole rung4 A continuation reach a complete KVM verdict,
and what remains after the recorded Workspace restart?

Setup: TEST invokes the existing rung4 A function check through make kvm-test
under the existing Makefile lock, using the exact terminal Source0 command,
Native37/global-VAR inputs, shared packager, declared global-type backend and
matched export engine. Source0 is reused without replay. Preparation records
20GiB available; later stages explicitly request the existing12GiB prerequisite.
The extended existing receipt/retry host control passes before launch.

| Check | Result | Evidence |
|---|---|---|
| Existing stage opt-in, receipt reuse and default-control diagnostic | Pass;9.5531s outer,1.38s pytest | results/test-20261104T073525Z/status.json |
| TEST rung4 A continuation | Interrupted during preparation; no original terminal test exit or A/KVM receipt; infrastructure125 assigned | results/test-20261104T084325Z/failure-summary.json |
| Recorded Workspace event | Container OOMKilled/restart at08:13:28; triggering process unestablished | Same intake's workspace-event.json, copied from RUNG2's retained record |
| Current rung4 recovery | Sole IMAGE controller38764 live; Source0 reused | results/rung4-isolation/full-source/A-owner.json |

Old TEST controller1567242 and census1574592 are absent. Node scratch is gone;
Workspace Source0, IR, prepared outputs, logs and recipes survive. The missing
original compiled program.o copies were intentionally retired by IMAGE after
terminal Source0; this is not a compiler refusal. The owner already starts the
sole canonical A recovery under the existing lock. TEST does not replay Source,
start another A writer, or launch B. IMAGE owns B after the required MEASURE
per-definition comparison against published rung2.

RUNG2 also retains corrected Source0 completion, the same infrastructure
interruption and its live canonical recovery9108. Its regenerated A/B remains
pending and its original accepted cohort stays separate. LINK's sole next
complete runtime check is queued under the existing test lock; the earlier
SIGKILL receipt remains failed. LIVE's old shared-RAM controller is absent with
no terminal root/export receipt, so no complete replacement result is inferred.
The function table records these scopes separately.

Limits: no exact original TEST/VM signal or first OOM victim is established.
Status125 is an explicit infrastructure assignment, not a compiler, verifier,
JIT, native-exception or guest exit verdict. A start-time availability sample
does not reserve memory. The new stage option's host diagnostic passes; full
KVM qualification remains pending with the recovered A path. No verification
counts, Source admissions or fresh image acceptance are reported.

Conclusion: this TEST attempt does not complete A. Its interrupted evidence is
retained and the existing sole recovery is followed without duplication. The
resource-code delta remains uncommitted until its focused KVM qualification;
TESTCUT retains ownership of unit cleanup.

## Explicit stage resource policy with actual KVM execution, November 4

Question: can new heavy rung stages wait for the existing operator memory
prerequisite while completed stages reuse their receipts and small controls
retain their current default?

Setup: the shared run_step gains an explicit minimum_memory option. It calls
the existing shared memory helper after checking a successful same-command
receipt. Full-rung A preparation/export and B build stages request12GiB;
default callers retain their previous behavior. The existing receipt/retry
host control is extended without adding a test item. TEST also runs the
existing finite production protocol function check through make kvm-test as
an opted-in stage, then repeats the same stage to check receipt reuse.
The finite check uses the declared retained KOPS-enabled E9 image, current
producer/extractor, and a2GiB guest. It is independent of the active full
rung recovery producers and invokes no full make test, new Source cohort or B.

| Check | Result | Evidence |
|---|---|---|
| Existing receipt/retry and default-control host test | Pass;9.5531s outer,1.38s pytest | results/test-20261104T073525Z/status.json |
| Actual production compile/load/run via explicit stage minimum | Pass;137.9125s outer,137.31s pytest | results/test-20261104T091612Z/receipt-summary.json |
| Same-command completed stage | Receipt unchanged; no second guest starts | Same run's resume.json |
| Full rung4 A attempt and recovery | Original attempt interrupted; sole IMAGE A recovery remains pending | Existing interrupted receipt and A-owner.json |

The finite run retains the negative untagged refusal, native/verified tagged
return7 and function/caller/runtime scope mapping assertions. Its stage memory
record satisfies the requested prerequisite. The host test checks successful
command reuse before waiting, failed-stage retry and unchanged default-control
behavior. Source0 reuse is also observed in the separate full-rung attempt.

Limits: the actual opted-in guest is finite and deliberately smaller than a
full cohort. This is host orchestration qualification with real execution,
not full A3/A4 acceptance, typed-callback-owner coverage or a new kernel build.
The20GiB preflight of the original rung4 attempt did not prevent the later
Workspace OOM restart; availability samples are not reservations. That attempt
keeps assigned infrastructure125 with its original test exit unknown. IMAGE
already owns the sole recovery. B remains IMAGE-owned after MEASURE's required
per-definition comparison with published rung2. No producer or B is duplicated.

Conclusion: the resource option and completed-stage reuse pass their focused
host and actual KVM checks. The existing module and existing test item are
extended; no parallel runner or new test case is added. Deciding raw outputs
and compiled controls remain retained; completed TEST scratch is cleaned.

## Current integration after GS write-footprint query, November 4

Question: does current production compile/load/run integration retain its
behavior after ADMIT927c92925a extends the original GS write-footprint query?

Setup: TEST reuses the existing finite protocol function check through make
kvm-test and the explicit stage memory option. The guest uses the declared
retained KOPS-enabled E9 image and current producer/extractor. No new full
Source cohort, A recovery or B job starts. Fresh memory satisfies the maintainer
prerequisite. The query records a GS template tag; its consumer must prove the
original source CPU template and destination binding. It grants no selected-
instance capability by the tag alone and changes no emitted instruction here.

| Check | Result | Evidence |
|---|---|---|
| Current production compile/load/run integration | Pass;64.5207s outer,45.18s pytest | results/test-20261104T093926Z/receipt-summary.json |
| Normal verifier and execution behavior | Untagged refuses; native and verified tagged return7; scope mappings hold | Same raw guest output and original test assertions |
| Owner fixed Native48 upstream negatives | Invalid/uninitialized registers and stack writes remain refused; no unsafe execution | Same run's owner-refusal-receipts.json and copied negative-results.csv |

Limits: this finite integration fixture does not itself exercise GS-specific
source authority or the CPU-template proof. The owner's original-source query
and fixed-image comparisons remain bounded separate evidence. No current-main
kernel composition, E6/class totals, new verification share, full A3/A4 result
or B acceptance is inferred. The existing A recoveries remain with their sole
owners. IMAGE owns B after MEASURE's per-definition comparison.

Conclusion: the current production integration passes and the owner's
refusal controls remain separately recorded. No new product failure needs a
workstream handoff. Deciding compiled controls and guest output remain retained;
completed TEST node scratch is cleaned. TEST's durable inputs are retained
because they remain reusable; no foreign or queued input is retired.

## Function source retained across data-only LTO links, November 4

Question: does KOPS746eaa0900 preserve the captured function source when a
later LTO link contains only data and function declarations, and does that
retained source still compile, verify and execute correctly?

Setup: TEST runs the existing native-record KVM fixture through make kvm-test.
The fixture builds real native IR with the declared matching frozen Kbuild
inputs, captures it using the current native_linkage_names plugin, and then
links a data-only unit with a function declaration into the same capture path.
It checks the capture is unchanged, lowers the retained source, and uses the
existing exporter/backend and matching retained guest image. Fixture outputs
stay under TEST's existing build directory; no full kernel link, Source cohort,
A recovery or B boot is started. Fresh memory meets the maintainer prerequisite.

| Check | Result | Evidence |
|---|---|---|
| Existing source-capture/native-record KVM | Pass;114.9954s outer,114.67s pytest | results/test-20261104T095219Z/receipt-summary.json |
| Later data/declaration-only LTO link | Function-source bytes remain unchanged | Original test assertion and commands.json |
| Retained source execution | Normal verifier accepts BPF; independent native/BPF record results agree | Raw native-record-extent/results.csv.gz and verifier output |

The change extends the existing capture pass: a module without function
bodies cannot replace the earlier function capture. Function declarations
alone do not count as source bodies. The fixture exercises both that observed
regression and the complete retained-source path through actual execution.

Limits: this is a finite compiler/capture control using its named matching
source/build/image/backend inputs. It does not produce a new complete rung,
current-main kernel, regenerated A/B verdict or verification-class result.
The active rung3/rung4 A recoveries remain with their sole owners. IMAGE owns B
after MEASURE's required per-definition comparison.

Conclusion: the capture fix passes the relevant actual KVM check. No new
failure needs a workstream handoff. Deciding source IR, native/BPF objects and raw
execution remain retained; completed TEST node scratch is cleaned. No foreign
scratch or queued input is removed.

## Nullable callback execution and fresh symbols, November 4

Question: does the accepted compiled caller preserve its NULL-owner source
guard during execution, and can the production loader resolve core symbols
while JIT symbols are present on a real AOT image?

Setup: TEST extends the existing callback-owner KVM fixture with the existing
driver's execution mode, selecting only its accepted literal-NULL object.
It reuses VABI d9529bfe75's paired production codegens and matching composed
kernel/BTF; the shared packager is built from the current checkout. The
separate existing empty-export fixture uses LIVE e7d3b4e3b2's declared exporter,
current local libbpf and retained AOT5 image. Both use 2 GiB guests through
make kvm-test, with fresh memory checks and the existing stage prerequisite.
Exact commands and inputs are retained in each raw command.json.

| Check | Result | Evidence |
|---|---|---|
| Nullable callback-owner KVM | Pass;50.7043s outer,50.34s pytest | results/test-20261104T101305Z/receipt-summary.json |
| Accepted NULL caller execution | Normal verification and execution return zero; baseline NULL and scalar-one negatives remain refused and unexecuted | callback-owner/candidate/caller-execution.csv.gz, run-0.csv.gz and paired caller logs |
| Fresh symbols on retained AOT5 | Pass;40.1576s outer,39.66s pytest | results/test-20261104T101423Z/receipt-summary.json |
| Repeated load/execute/close and empty export | Fresh _stext binding matches independent core scan; live-JIT namespace scans complete; programme returns17/29 and empty export succeeds | empty-export/symbols.stdout.gz and objects/objects.csv.gz |

Limits: these are finite checks with declared retained kernel/compiler inputs
and current shared host code. The run used LIVE's then-local libbpf repair. Parent a563bc9b6d now pins that same qualified
effc0b6f7616 source after its kernel publication; the recorded KVM receipt
already used it. This is not a new composed current-main kernel. The nullable Native-entry
controls retain their EOPNOTSUPP/trusted result: executing the compiled NULL
caller does not establish native-target admission or replacement. The symbol
fixture makes no publication and does not complete the held full transaction.
Neither check supplies a fresh complete rung A/B verdict or verification share.

Conclusion: both relevant execution checks pass. The existing callback test
now requires actual execution for its positive case without executing refused
objects or adding a test item. The function table and central terminal logs
are current. Deciding small compiled inputs and guest outputs are retained;
completed TEST scratch is cleaned. No new failure needs a workstream handoff.

## Packed runtime payload transaction controls, November 4

Question: does LIVE7819000f69's DWARF-free packed runtime copy still load,
publish, run and restore through the existing transaction?

Setup: TEST reuses the already-completed real KVM checks from LIVE's same
published change. The existing verifier-first transaction fixture uses the
matching retained Native49 image/module and modern loader, with 2 GiB guests.
It checks code/BTF/stack preservation, unchanged original objects, packed-cache
reuse, interrupted packed-file repair and migration of an unstripped cache.
No duplicate producer or guest is started.

| Check | Result | Evidence |
|---|---|---|
| Completed finite transaction controls | Pass;26.8855s combined | results/live-scope/current-rungs/gzip-memory/qualification/native49-modern/status.json |
| Successful publication | Native8,11,1 becomes308,411,1 during workload and restores8,11,1 | Existing success/tiers output |
| Failed workload | Expected workload exit7; original output restored | Existing failed-workload/tiers output |
| Rejected publication | Expected publication refusal; original behavior and restoration retained | Existing failed-publication/tiers output |

Limits: the earlier AOT5/module-BTF lookup failure and old-loader mismatch
remain owner-recorded fixture limitations. This passing matched Native49
control does not clear the incomplete full Native1 composition, full
Native2/AOT5 transaction, or any full rung. Source/Native debug inputs remain
retained; TEST reports no whole-image size, admission or memory-peak result.

Conclusion: the generic packed-copy change has the needed finite execution
qualification. Exact adopted command/status/output extracts are retained in
results/test-20261104T101305Z/packed-owner-receipts.json and the function table.
Rung3 and rung4 A retain their sole active owners and have no terminal A/B
receipts. IMAGE owns rung4 B after MEASURE's per-definition comparison.

## Native readonly import facts reuse, November 4

Question: does reusing the caller's existing Native type facts preserve the
actual readonly-body import and verified execution?

Setup: TEST adopts LIVE478c55f211's completed baseline/candidate checks in the
existing header-layout KVM fixture. Both use a coherent types-plugin bundle,
the matching retained Native49 image, the existing trusted-entry packager and
native-result control with a real kernel context. No duplicate guest or Source
run is launched. The host source-contract control exercises owned and borrowed
facts while preserving the original annotated-body exclusion.

| Check | Result | Evidence |
|---|---|---|
| Existing coherent baseline KVM | Pass;12.8603s; readonly import occurs, normal-verifier load and native/kernel parity pass | Owner kernel-context-comparison.json |
| Existing facts-reuse candidate KVM | Pass;15.1041s; same import and verified native/kernel parity | results/test-20261104T102023Z/owner-receipts.json |
| Existing source-contract host control | Pass | Owner kernel-context-host-status.json |

Limits: earlier synthetic-caller export/link parity failures are retained in
both arms, with identical replacement text; they do not identify a regression
from borrowed facts. The corrected execution fixture uses a real kernel context
for its pointer ABI. This finite result establishes no full-image acceptance,
performance benefit or verification share. The published frozen full Source
compiler is unchanged. Rung3/rung4 A recoveries remain active with sole owners.

Conclusion: the generic facts reuse has the relevant actual KVM qualification.
The function table records the result and its limits; no new failure needs a
workstream handoff. Original owner raw output remains retained.

## Current component-AOT container versions, November 4

Question: does the existing per-container version function still execute
correctly after the shared loader/libbpf changes, including concurrent readers,
shared data, independent selection and rollback?

Setup: TEST runs the existing function_check through make kvm-test with the
matching retained component-AOT image, Native BTF and prepared compiler/loader
inputs. The host uses current shared preparation and libbpf. The pre-existing
foreign fixture draft observes actual BPF retirement rather than assuming a
fixed delay; its exact diff is retained without editing or committing it.
The 2 GiB guest starts after fresh memory checks meet the maintainer prerequisite.
No full Source, kernel link or duplicate A/B producer is launched.

| Check | Result | Evidence |
|---|---|---|
| Current per-scope KVM function | Pass;91.4481s outer,87.84s pytest | results/test-20261104T102456Z/receipt-summary.json |
| Continuing container readers | Shared lower pages remain identical through independent version selection, switching and rollback | scope-aot/versions.csv.gz and switches.csv.gz |
| Actual publication and cleanup | Normal verification, kernel_rule publication/restoration and original BPF identity set restored; no kernel warnings | scope-aot/transaction-a.json.gz, transaction-b.json.gz, bpf-retirement.log.gz and dmesg.gz |

Limits: the image and prepared target/compiler/loader are the declared retained
component configuration. This is current shared-host-path execution, not a new
current-main composed kernel, complete-source scope replacement, full A/B rung
or experimental task-cost result. Full rung3/rung4 A remain with their existing
sole owners; IMAGE owns rung4 B after MEASURE's required comparison.

Conclusion: the needed container-scope function passes on its current declared
inputs. No new failure requires a workstream handoff. The function table and central
terminal log are updated. Small deciding compiled controls and all guest output
remain retained; completed TEST scratch is cleaned without touching peer files.

## Guarded optional callback owner execution, November 4

Question: does VABI39bec2a511 preserve both the original NULL guard and an
independent early return when deriving an optional callback-owner interface?

Setup: TEST runs the existing callback-owner KVM fixture through make kvm-test
with EBPFOS_CALLBACK_OPTIONAL_OWNER=1. It uses the repair's paired production
compilers and matching retained custom-BTF kernel/Native ELF, plus the current
shared packager. Only the accepted literal-NULL compiled caller is executed;
its volatile selector distinguishes the original guarded path from the early
return. Refused scalar-address and explicit-role controls remain load-only.
The 2 GiB guest starts after fresh memory checks meet the maintainer prerequisite.
Exact commands and declared input paths are retained in raw command.json.

| Check | Result | Evidence |
|---|---|---|
| Current optional-owner KVM fixture | Pass;49.6515s outer,49.27s pytest | results/test-20261104T104218Z/receipt-summary.json |
| Accepted NULL caller execution | Normal verifier accepts; selector zero returns0 and nonzero returns17, so both source paths execute | callback-owner/candidate/run-0.csv.gz and caller-execution.csv.gz |
| Refusal controls | Baseline optional caller remains refused; scalar address1 remains refused in both arms and unexecuted | Paired callers.csv.gz and verifier logs |

Limits: this is a finite compiler/interface check on the named retained kernel,
not a newly composed latest-main image. The Native-entry fixture retains its
EOPNOTSUPP/trusted result; the executed NULL-owner caller does not establish
non-NULL Native callback effects or publication. No complete rung A/B, canonical
verification share or full-image result is inferred. Corrected rung3 has now
published its provider index and continues the second host packaging pass;
rung3/rung4 A remain incomplete with sole owners. IMAGE owns rung4 B after
MEASURE's required comparison.

Conclusion: the new optional-owner rule passes its relevant actual execution
check with distinct source-path results. No new failure needs a workstream handoff.
The function table and central terminal logs are updated. Small deciding
compiled controls and guest output remain retained; completed TEST node scratch
is cleaned without touching peer or queued files.

## Current Native1 compiled import closure, November 4

Question: do current shared component compiler/linker changes preserve compiled
private-callee execution and completed-component resume on the retained Native1
control?

Setup: TEST runs the existing import-closure KVM fixture through make kvm-test.
It uses the matching retained Native1 image/exporter and qualified production
backend, builds the current shared host tools in TEST-owned node scratch, and
executes the original native and linked JIT versions in a real 2 GiB guest.
Fresh available memory meets the maintainer prerequisite. No complete runtime
composition, full kernel link or duplicate rung producer is started.

| Check | Result | Evidence |
|---|---|---|
| Existing finite import-closure KVM | Pass;84.8907s outer,84.24s pytest | results/test-20261104T105425Z/receipt-summary.json |
| Compilation and resume | Compiled private callee is retained; completed component is reused without recompilation | Existing fixture assertions and compiled-control/ |
| Actual execution | Normal-verifier export succeeds; original native and linked JIT results agree | guest-import-closure/export/ and execution/ |

Limits: the finite source fixture is a synthetic root/private-callee component,
not a complete Linux-source takeover. It qualifies the current shared builder
and import/calling path on the named retained kernel; it makes no live-native
entry publication, complete-runtime parity or every-image-entry restoration
claim. The complete Native1 retry stays held for corrected rung3/rung4 A.

Conclusion: the relevant compiled import-closure execution passes. Original
small source/object inputs and guest output remain retained; completed TEST
scratch is cleaned without touching peer or queued inputs.

## Finite real-AOT replacement and missing scope prerequisites, November 4

Question: can the original compiled payload on the actual Native2/AOT5 image
replace entries under the existing workloads, and can that same artifact run
the per-view function check?

Setup: TEST adopts LIVEfec1e52119's completed existing function checks, without
a duplicate guest. They use the real Native2/AOT5 image and original compiled
payload subset plus the existing live hex observer. Selection retains the
original plan order and bindings and does not filter load/publication outcomes.
Both checks retain the original BusyBox, virtio console/block and continuing
observer workload with 2 GiB guests. Exact inputs/config and commands are under
results/live-scope/current-rungs/finite-aot5-33/.

| Existing function check | Result | Evidence |
|---|---|---|
| aot-entry replacement | Pass;21.1309s; workloads and observer agree before/during/after, published entries restore | TEST105425Z/finite-aot-entry-owner.json and original guests/aot-entry/run/ |
| aot-view selection | Fail before publication;8.6085s; mkdir /sys/fs/cgroup returns EPERM | TEST105425Z/finite-aot-view-failure.json and original scoped/ |

The owning Native2 kernel configuration disables cgroups and PTVIEW and uses
the guess unwinder rather than reliable stack support. This is a prerequisite
failure of that artifact, not a newly identified compiler/verifier regression.
LIVE already records the error and the coherent Native9 configuration that has
the needed facilities. Its full Source remains held for rung3/rung4 A. No
selector fallback, test weakening, foreign configuration change or full writer
is requested. The exact failed test, error, configuration and rerun argv/env
are retained in the failure JSON and this commit's record for LIVE.

Limits: the entry pass is finite; it does not complete whole-image replacement
or the held full transaction. It uses the old canonical packed bytes and
supplies no compact-payload memory result or M4 C-definition result. Loaded
retired-init bodies remain unbound under their original producer reason. The
same-artifact per-view failure remains visible alongside the independent
passing retained component-scope and experimental task controls.

Conclusion: actual finite AOT entry replacement/restoration passes; per-view
acceptance is unavailable on this Native2 artifact and remains open for the
coherent supported inputs. The function table and central receipts preserve
both outcomes and the complete-image hold. No new breaking code commit is
inferred, and no peer job or scratch is touched.

## Production protocol with diagnostics disabled, November 4

Question: does the production compiler/verifier protocol still reject and
execute the expected programmes on VERIFY3fb30f9f5c's diagnostic-capable kernel,
with its stronger diagnostic contracts actually disabled?

Setup: TEST extends the existing default-scope function check to record the
kernel ablation parameter when present and require its production value zero.
Older kernels without that diagnostic parameter keep their existing path. The
check still runs real source extraction, lowering, backend emission and native
comparison; no new test item, product selector or call-path check is introduced.
It uses the declared matching E10 candidate, current shared host tools/libbpf,
a 2 GiB guest and no diagnostic boot argument. Available memory initially falls
to9GiB, so the existing stage wait holds the compiler/guest until the authorized
minimum is met. Raw central output retains the wait and actual start.

| Check | Result | Evidence |
|---|---|---|
| Existing production protocol KVM | Pass;116.7961s stage,116.36s pytest | results/test-20261104T110532Z/receipt-summary.json |
| Actual diagnostic parameter | Zero, read inside the booted guest | default-scope-compiler/run/verifier-ablation.gz |
| Verification and execution | Untagged program refuses; tagged verified/native results agree; source/function/caller/runtime scope mapping passes | Existing results.csv.gz and verifier logs |

Limits: this is the named matched E10 kernel and finite source-protocol fixture,
not a newly composed latest-main full image or complete rung. The check grants
no diagnostic A1/A2 acceptance production credit. VERIFY's separately recorded
diagnostic replay and collector quarantine remain their own evidence. Reported
stage duration excludes the preceding resource wait and is not a performance
baseline. Full rung3/rung4 A retain their active owners; no Source or B replay is
started.

Conclusion: normal production execution passes on the diagnostic-capable
candidate, and the existing function check now catches accidentally enabled
diagnostic arms. Small deciding compiled controls and guest output remain
retained; completed TEST scratch is cleaned. No new product failure requires a
workstream handoff.

## Current experimental task version protocol, November 4

Question: does the existing task-selected entry function still switch and roll
back correctly through thread and non-task contexts after PLT292813c9af?

Setup: TEST runs the existing function_check through make kvm-test with the
matching retained experimental PLT image and prepared controller, module and
BPF bodies. The current shared runner uses a finite 2 GiB guest and preserves
the existing small-guest resource behavior. No kernel link, full Source or
cost-measurement replay is started.

| Check | Result | Evidence |
|---|---|---|
| Existing task-entry KVM function | Pass;9.6849s stage,9.32s pytest | results/test-20261104T110952Z/receipt-summary.json |
| Selection and switching | Independent thread decisions, switch/rollback/resume boundaries and non-task defaults pass | task-entries/checks.csv.gz, threads.csv.gz and context/update receipts |
| Cleanup | BPF retirement and module unload succeed without kernel warnings | task-entries/thread-retirement.csv.gz, rmmod.rc.gz and dmesg.gz |

Limits: these are the declared retained experimental inputs with the current
runner. This is not production architecture, a new current-main module build,
a cost threshold or complete-source scope qualification. The independent
Native2/AOT5 per-view configuration failure remains visible; the task control
does not clear it. The earlier current component-container pass remains
separate. Durations describe qualification work, not performance acceptance.

Conclusion: the task protocol passes its real KVM regression check. The table
and central terminal receipts are updated, with primary per-scope limitations
preserved. All guest evidence remains and completed TEST scratch is cleaned.

## Finite compact packed replacement and current storage inputs, November 4

Question: does the existing generic DWARF-free packed-object preparation still
publish, execute the observer/workloads and restore original entries on the
real AOT5 image?

Setup: TEST adopts LIVEbf02edd35b's completed existing aot-entry KVM check,
without replaying a guest. It uses the same original-plan finite payload and
live hex observer on the actual Native2/AOT5 image, now passed through the
landed packed-object preparer. Original compiler frame and opaque producer
source-copy records are retained; object names are renumbered consistently.
The existing BusyBox/virtio and continuing observer run in a 2 GiB guest.
Current durable input roots are LIVEAOT-inputs/native2-live/finite-packed and
finite-original. Exact original setup and command corrections remain in the
owner raw directory; no deleted full-image alias is treated as current input.

| Check | Result | Evidence |
|---|---|---|
| Existing finite compact-packed aot-entry KVM | Pass;27.0368s supervised,25.03s pytest | results/test-20261104T112907Z/owner-receipts.json |
| Actual publication/workload/restore | Continuing observer and BusyBox/virtio agree before/during/after; published entries restore without transaction errors | Original finite-aot5-33-packed/guests/aot-entry/run/ |
| Durable regression inputs | Both finite input roots retain plan, fixture and loader | Owner bf02edd35b retention record |

Limits: this is finite real-image replacement, not whole-image acceptance,
complete source-copy accounting or a full-transaction memory-peak result. The
Native2 per-view configuration prerequisite failure remains unchanged; the
updated reproducible input root is the durable finite-original case, not the
retired scratch folder in the historical command. TEST does not run that
failure again or infer a configuration repair.

LIVE intentionally retired held complete Native2 aliases and the unfinished
Native9 capture. Native2 retains Native/lowered inputs for fresh census and
preparation. Native9 needs a new coherent capture and Source compile after the
hold; its incomplete journal cannot resume alone. The owner's committed
regeneration instructions use existing configure/build/compiler entry points.
Never reuse old success receipts for missing outputs, deleted provider files
or retired reuse-prepared paths. This retirement is not a compiler refusal.

Corrected rung3 is separately maintainer-paused for disk space, with rung4
first; TEST sends no resume signal. Rung4's completed-IR archival is also
separate: before any full census stage1 retry after failure/restart, restore
all of IMAGE's completed durable archives under its exact receipt commands,
then resume exact completed Source0 without Source replay. Current A binding
and export retain their required load IR and objects. No full producer,
configuration, foreign job or queued input is changed by TEST.

Conclusion: compact packed replacement has real-image finite KVM qualification.
The function table and owned maintainer row now distinguish retained finite
inputs, retired full inputs, regeneration requirements and the separate rung4
restore prerequisite. Full runtime/live work remains held and full A3/A4
acceptance remains pending.

## Per-CPU aliases, anonymous binding limits and dispatch cleanup, November 4

Question: do the newly published compiler repairs retain their existing actual
KVM execution controls, and what remains unexecuted?

Setup: TEST adopts completed owner KVM results without another build, guest or
cost replay. KOPSfa9343068a's existing defined/external per-CPU fixture uses the
matching KOperations image and source including an original storage alias.
VPOINTERed14cd72c3's existing named-alias fixture uses its retained image and an
independent native/map adapter. PLTdb97cf4c59's corrected existing dispatch
fixture uses matching retained experimental current-route inputs.

| Control | Actual outcome | Evidence |
|---|---|---|
| Per-CPU aliases | Pass;46.85s pytest; loads/CPU execution agree, JIT keeps GS and no CALL | Owner alias-guest/percpu/ output and alias-guest.log |
| Named-array alias regression | Pass;7.91s pytest; ordinary verified execution agrees with native | Owner named-alias results and verifier log |
| Corrected dispatch cleanup | Controller/check assertions and module unload pass | Owner dispatch-indexed-pairs/1-current/dispatch-cost/ |

The KOPS pre-repair whole assembly preparation failed with Alias must point to
a definition, __pi_gdt_page. It exposed an invalid representation created by
storage import; the original source passes LLVM verification. The initial
fa9343068a declaration transport was subsequently found unsound for alias/base
address equality: distinct imported globals let LLVM fold equality false.
KOPSa1259a3772 supersedes it by retaining original address expressions for
non-interposable aliases; replaceable identities await actual binding. The
historical per-CPU pass above did not establish alias/base equality or directly
exercise an alias operand. It remains a bounded execution result, not a
completed assembly/admission replay or new alias memory authority.

The anonymous-binding KVM control deliberately retains only named arrays for
execution through its map adapter. New anonymous identities are host-bound and
have a Native DWARF allocation witness; no actual anonymous kernel-storage
access was executed. That stronger execution qualification remains open. The
passing regression must not be presented as in-place Linux anonymous access.

PLT's initial fixture attempt completed its controller but immediate module
unload returned EBUSY. It remains under 1-current-retirement-failure. The
published corrected check observes ownership retirement before its global
baseline and module unload; the retained current-route attempt passes. This
is a fixture-lifetime observation, not a newly failing production commit. Cost
goals and scalar timing conclusions stay in the owner's experiment, separate
from functional pass and the held full-source scope work.

Limits: these are the named finite inputs and actual controls. No complete
rung, latest-main composed kernel, Linux workload performance, verification
share or newly executed anonymous access is inferred. Exact adopted proof and
limits are results/test-20261104T115157Z/owner-receipts.json. Existing primary component
scope pass, Native2/AOT5 per-view prerequisite failure and full A3/A4 status
remain separate.

Conclusion: the available per-CPU/named-array/experimental dispatch regressions
pass, with the anonymous-execution gap and earlier unload failure explicit.
The function table retains those limits. No duplicate job, peer scratch or
new production implementation is introduced.

## Pooled source identity, union metadata and real-AOT owner lifecycle, November 4

Question: do the current published repairs retain their real KVM checks, and
can the same finite real-AOT entries be reacquired after a competing owner is
rejected and cleaned up?

Setup: TEST adopts completed owner controls without a new guest, source replay
or benchmark. VPOINTERd66a7419d0 uses its frozen matching SDK/image and the
existing named-alias fixture. ADMIT19bd3d41f0 has fresh production load/refusal
checks with fixed Native48/49 inputs. LIVE92273ecb1d and6ff5b449f9 reuse the
durable compact finite AOT5 Linux-source payload, original BusyBox/virtio
workloads and continuing observer in 2 GiB guests. Disposable diagnostics
extend the existing live function check; no loader/kernel implementation or
configuration change is introduced.

| Check | Actual result | Evidence |
|---|---|---|
| Pooled binder regression | Pass;36.37s; ordinary verified named-array execution agrees with native through map adapter | Pooled-storage owner named-alias raw directory |
| Union pointer-cell metadata | Actual Native48 verifier refusals retained; Native49 loader EINVAL earns no safety credit | Owner negative-results.csv and production load receipts |
| Overlapping owners | Pass;19.2108s; contender reaches publication and gets expected EBUSY; observed active entry/workload and first-owner restore remain correct | Owner finite-aot5-owner-conflict/ |
| Reacquisition | Pass;21.1184s; fresh owner publishes/runs/restores after earlier conflict cleanup and detach | results/test-20261104T120956Z/owner-receipts.json and owner finite-aot5-reacquire/ |

Limits: pooled anonymous identities are bound on the host with Native DWARF
allocation evidence. The KVM regression still executes named arrays using
independent map storage; anonymous in-place Linux access remains unexecuted.
The union rule supplies value-independent whole-cell coverage and preserves
actual store/type/lifetime checks; no new union-body execution is claimed.
LIVE's observer snapshots establish preservation of its observed hex entry,
not independent snapshots of every target. Its separate owner transactions
reuse the same finite entries and supply no complete M4 definition count,
full-image acceptance or full peak-memory result. Expected publication EBUSY
is a passing negative control, not a compiler refusal or regression.

The IMAGE completed-IR archive is now published by b02369eab8. Its raw
completed-source-ir-retirement-20261104T110756Z.json is statecomplete; the
durable archive is present and its job finished successfully. Before any full
rung4 stage1 retry, await any retirement still running and restore all such
archives using their exact receipt commands, then reuse exact Source0 without
replay. No restore or duplicate Source/A was run for the active continuation.
The function table retains the exact command and canonical-target equivalence.

Conclusion: the available controls pass with their execution scope explicit.
The finite real-AOT lifecycle preserves the observed active owner and allows
fresh ownership after rejected-owner cleanup. Anonymous in-place access,
Native2 scope prerequisites, the new common-table reader route and complete
A3/A4 acceptance remain open. All original raw output remains with its owners;
TEST changes no peer code, job or scratch.

## Callback inputs, released frame storage and source alias use, November 4

Question: do the current callback-input and loader-lifetime changes retain
their real KVM checks, and does the per-CPU fixture actually use its declared
alias in source before ordinary optimization?

Setup: the existing make kvm-test path ran callback owner arguments and the
trusted-source absent-context case against the composed VPOINTER image/BTF,
with VABI's paired baseline/candidate codegens and current loader source.
The existing per-CPU check uses the matching KOPS image/BTF. Its defined mode
now reads original_offset_alias. Clang retains frontend IR for an explicit
alias-use assertion, then opt applies the fixture's original O2 normalization
before the unchanged production KOperation/x86 passes and backend. No new
unit-test item or production implementation is introduced.

| Check | Actual result | Raw evidence |
|---|---|---|
| Callback inputs and frame release | Pass;61.0940s outer,60.01s pytest | results/test-20261104T122345Z/receipt-summary.json |
| Source alias plus ordinary normalization | Pass;30.0414s outer,28.84s pytest; defined/external CPU results agree and JIT keeps GS without CALLs | results/test-20261104T130525Z/receipt-summary.json |
| Direct unnormalized alias diagnostic | Backend exit8 on GS operand; same raw base-symbol control emits successfully; no intended alias guest ran | results/test-20261104T125401Z/raw-alias-reproducer.json |

The callback data checks remain load-only. Typed current-task data passes the
input boundary but later callback BTF identity still refuses; scalar, NULL
and incompatible/untrusted controls retain their negative boundaries. The
accepted NULL/independent early-return caller runs and returns its expected
values. No Native callback execution or entry publication is inferred.

The frame test checks that synchronous loading/retries release frame names,
tables and entry sizes and clear their object fields while retaining the JIT
and tracing context. Its fixed attachment refuses as expected; this check
does not execute or successfully attach that trusted source. LIVE5e3479a5a7's
separate finite real-AOT execution receipt supplies its own bounded execution
qualification; no full-image peak-memory benefit has been measured.

Initial TEST fixture attempts are retained:123935Z used a parser that stopped
at inline-assembly clobber braces and an overly broad selector;124834Z placed
a module pass in a function pipeline. These are TEST setup failures.125401Z
then supplied valid raw alias IR directly, which the per-CPU lowering did not
recognize; emission reported invalid register/token name at movq GS:(r2+0).
The same raw base-symbol input passed. The durable reproducer records exact
plugins, backend, BTF, lowering and emission argv. No production breaking
commit is identified: restoring the original O2 normalization makes the
strengthened existing KVM fixture pass. This does not establish arbitrary
raw-alias support or alias/base equality; the latter has separate LLVM
controls in KOPSa1259a3772. Earlier fa9343068a transport is superseded as
recorded in the corrected historical paragraph above.

Limits: these checks qualify their declared finite inputs, with normal
verification and retained negative outcomes. They do not complete corrected
rung3/rung4 A/B, full runtime publication, Native2 per-view prerequisites or
anonymous in-place kernel-storage access. The existing owners retain their
full jobs; TEST started no duplicate. Completed TEST scratch was removed,
with compiled controls and exact failure inputs retained durably.

Conclusion: the callback and loader controls pass, and the per-CPU check now
proves actual source alias use followed by its ordinary normalization and
KVM execution. Direct unnormalized alias emission remains a reported limit.
The function table distinguishes these results from full-image acceptance.

## Current mapped reader and experimental held/file controls, November 4

Question: do the current finite AOT reader and completed experimental
scope/lifetime controls execute successfully, and what compatibility fails?

Setup: TEST consumes completed owner real-KVM receipts, without duplicating
builds, guests or performance matrices. LIVE6ecf094e44 uses the unchanged
compact Native2/AOT5 inputs and current mapped scope-record reader. PLT's
fc37cfea01 report uses matching experimental images, the existing tightened
held-call control and the existing process/file scope check.

| Function check | Actual result | Raw evidence |
|---|---|---|
| Current finite AOT reader | Pass;49.342477s; publication, workload and restoration complete; source-scope records equal matched baseline | results/live-scope/current-rungs/mapped-scope-records/ |
| Current tier failure/rollback outcomes | Pass;41.101978s; metadata survives Unicode/CRLF/EOF inputs, expected publication refusal and workload-failure rollback retained | Same owner mapped-tiers receipts |
| Held-call updates/retirement | Pass; callers survive update/rollback and old-ID retirement, first subsequent return correct | results/plt-poc-2026-11-04/held-update-retirement-final/ |
| Process/file scope | Pass; selection captured on creation persists across FD transfer/detach, fresh opens default | results/plt-poc-2026-11-04/process-file-conjunction-boots/ |
| Ftrace coexistence | Compatibility miss; accepted filter/tracer observes native events and no stubbed events | Held-run ftrace status and trace output |

Limits: held tests retain task/scope leases and do not isolate the stack
scanner, deterministic in-stub suspension or physical allocator-free time.
File-bound callbacks bypass the task-selector context guard; arbitrary queued
user work is not qualified. Kprobes are disabled and active IBT was not run.
The original experimental kernel1891ea03 implementation reserves/bypasses the
fentry site; PLT's report exposes that compatibility miss, not a newly broken
production commit. Its exact reproduction uses EBPFOS_PLT_HELD=1 with existing
test_task_entry_versions and /workspaces/plt-inputs/retire; the owner's config
and raw command retain matching image and argv. No speculative fix is made.

The reader result is a finite real-AOT transaction. Snapshot RSS and shared-host
timing do not establish whole-image peak savings or speedup. Corrected A3/A4,
full runtime publication, Native2 per-view prerequisites and the pending new
common-table kernel reader remain separate. TEST started no duplicate full job.

Conclusion: current finite AOT loading and the bounded lifetime/file controls
pass. Ftrace compatibility remains an explicit experimental failure. The
function table records both, with exact owner intake in
results/test-20261104T132112Z/owner-receipts.json.

## Attribution of infrastructure pauses, November 4

Question: did the observed rung3/rung4 stops establish a compiler or verifier
failure? Setup: inspect existing controller states and terminal receipt
presence only; reuse the maintainer's dated signal-owner relay. No guest,
compiler, kernel link, Source replay or replacement job is started.

| Observation | Result |
|---|---|
| Rung4 earlier stop/resume | Maintainer attributes12:36:53 stop and12:39:53 resume to its volume/node guard; prior IMAGE observations alone could not identify the sender |
| Rung3 earlier relay | Maintainer relay called12:47:31 a pause; direct guard log later confirms it was resumption; TEST sends no signals |
| Current controller state | Both existing controller/census pairs present; no corrected terminal A/B receipt |
| New heavy stage | Not started: Workspace volume remains below40GiB; available memory was10GiB initially and14GiB at receipt sampling |

Evidence: results/test-20261104T132436Z/infrastructure-observation.json and
central log/.rc0 retain the timestamped resource and process observation.
Limits: maintainer attribution is a supplied relay, not a TEST observation
of the signal syscall. Process presence and completed Source receipts do not
establish full admission or boot acceptance. Existing source-archive restore
requirements still apply before any full rung4 stage1 retry.

Conclusion: record infrastructure throttling with its attributed owner and
keep corrected A/B pending. TEST changes no guard, live job, peer scratch or
resource policy. No new compiler/verifier failure or breaking commit is
inferred from these pauses.

## Cross-BTF callback check and retained runtime transaction, November 4

Question: does the published callback-layout repair admit its valid typed
inputs while preserving layout refusals, and do the matching retained runtime
bodies publish and preserve native workload output?

Setup: TEST runs the existing make kvm-test callback-owner node twice with
VABIcb7fa28f8c's matching candidate image/BTF and paired production codegens.
Each guest uses2GiB; no full stage or kernel link starts. The namespace mode
uses the Linux unsigned-char ABI, while the existing wrong-layout mode keeps
its mismatched record. Separately adopt completed LINK6f8677fd9c finite Native1
KVM receipts and VPOINTER7a96dd1437's existing named-array KVM regression.

| Check | Actual result | Evidence |
|---|---|---|
| Callback namespace candidate | Pass;136.083955s outer,119.83s pytest; valid typed data callers load | results/test-20261104T132832Z/positive/ |
| Wrong-layout candidate | Pass;31.172961s outer,30.44s pytest; incompatible record remains refused | Same run wrong-layout/ |
| Finite retained runtime transaction | Pass;15.617968s; verified loads, native entry publication, native/linked workload equality and synchronous detach | results/link-runtime-takeover-20261103/resident-control/ |
| Component module move | Pass;88.992575s; real export and private compiled-callee/native output equality | Same root context-reader/ |
| Array binder regression | Pass;51.81s pytest; ordinary verified named-array/native-map output agrees | VPOINTER final published guest-test.log |

The callback check keeps scalar, NULL and incompatible-target controls
negative. Only the existing NULL/early-return fixture executes. New typed
data callers are load-only; no Native callback runs, attaches or publishes.
This clears the earlier focused cross-namespace identity refusal on the
matching kernel, without claiming whole-cohort admission or a full-rung gain.

The runtime transaction uses retained private and bound components. The
private load invents no independent text binding. Actual kernel_rule
publication, BusyBox, virtio block/console and accept syscall error-path
outputs pass; the receipt records restored after synchronous detach. This is
not an independent byte audit of every entry. The moved-module linker's
actual KVM-produced binary is retained and host-qualified separately from
its earlier memory diagnostic. Full runtime recipe remains unchanged.

LINK intentionally deleted complete runtime-compiled, runtime-components
and runtime-catalog products for disk recovery. After corrected A3/A4 or a
maintainer instruction releases the full-run hold, reconstruct matching
Source/UNITS, catalog and composition using the retained rebuild commands.
Passed historical stage receipts cannot substitute for deliberately absent
outputs. Finite inputs remain independently retained and valid.

The array binder's KVM execution uses independent map storage for named
arrays. Additional anonymous identity/type recovery is host proof, not
executed in-place Linux storage. The gap remains explicit. No producer or
verifier coverage totals are measured or reported by this intake.

Limits: raw commands, inputs, verdicts, compiled controls and owner receipt
references are retained in results/test-20261104T132832Z/receipt-summary.json;
central log/.rc0 records both TEST invocations. Corrected full A3/A4, complete
runtime, Native2 scope prerequisites and the new common-table reader remain
pending. Completed TEST scratch is removed; peer jobs and scratch stay intact.

Conclusion: the current callback positive and wrong-layout checks pass;
finite runtime publication and native workload parity also pass. Preserve
their bounded execution scope and full-product rebuild prerequisite in the
function table.

## Decoded protected-CALL body transport, November 4

Question: does UNITS extraction retain the decoded projected-ABI target body,
so compiled execution can call it rather than importing a different native
ABI? Setup: reuse KOPSaf979c7ee0's completed extracted protected-CALL fixture,
the separate canonical native oracle and pinned KOperation-enabled1891ea03
BPF image. TEST reads the real guest serial/execution/verifier outputs and
extracted IR without duplicating a build or guest. Source and exact commands
remain with the owner under protected-extraction-kvm/.

| Check | Actual result |
|---|---|
| Extracted protected targets | Definitions remain with the caller in the extracted IR |
| Native/BPF execution | Paired CASE outputs agree; both guest execution markers return0 |
| Real cp_new_stat extraction | Target body retained; later KOperation registration remains an explicit refusal |
| Native CALL fault delivery | Untested |

The command's BPF image alias resolves to the same pinned image recorded by
its summary. This is an older paired image, not current-main kernel acceptance.
The fixture executes compiled code with the existing verifier/JIT; it grants
no permission to register compound descriptors or hide later failures. The
ordinary call policy and unavailable-body behavior remain unchanged.

Limits: this qualifies finite compiler transport, not whole-rung compilation,
full KVM A, AOT boot, actual native fault delivery or any new admission total.
Corrected rung3/rung4 controllers remain present without terminal A/B receipts.
The table preserves those pending verdicts and the existing archive-before-
retry and resource constraints. No Source replay, signal or scratch change
was made. Exact receipt references are in results/test-20261104T133855Z/owner-receipts.json.

Conclusion: decoded target-body retention has a real matching-execution
control; actual fault delivery and complete corrected A/B remain open.

## Maintainer disk-pause log correction, November 4

Question: does the stopped corrected rung3 represent a failed compiler, and
which event does the existing maintainer log actually record?

Setup: read the existing volume/node guard log and current process states;
make no signal, configuration or product changes. Pushed product main is
unchanged. No existing KVM result needs replay for an infrastructure pause.

| Event | Direct log observation |
|---|---|
|12:47:31 rung3 | Resumed; corrects the13:20 maintainer relay's pause label |
|13:54:01 rung3 | Paused for disk pressure at volume19.8GB/node92.7GB |
| Current corrected acceptance | Both A/B terminal receipts absent; rung3 owner/census stopped and rung4 present |

The earlier relay remains historical evidence in its original raw receipt;
its affected report sentence is corrected, rather than treating the copied
relay as a direct signal observation. results/test-20261104T135845Z/infrastructure-observation.json retains the new process,
resource and terminal-receipt observation beside a copy of the guard log.

Limits: this reads the maintainer's own action log, not a kernel audit of
signal syscalls. A paused process has no new compiler/verifier failure or
execution verdict. Existing archive restoration and full-run resource rules
remain in force. TEST does not change the guard, resume a peer, start another
heavy job or remove peer inputs.

Conclusion: corrected rung3 is infrastructure-paused by the existing guard.
Record13:54:01 as the pause and12:47:31 as resumption; keep full A/B pending.

## Supplied-plan compaction and an expanded-input namespace failure, November 4

Question: does the current supplied-plan path retain real AOT replacement and
restoration, and what stops the larger original-input transaction?

Setup: TEST runs the existing make kvm-test/function_check entry test with
LIVEa882c117de's current shared path, retained finite original and already-
packed plans, the durable mapped-reader loader and matching AOT5 image. Each
guest uses2GiB. No full stage, kernel link, Source replay or failing-cohort
rerun is launched. Reuse the owner's completed larger-input KVM failure.

| Check | Actual result | Evidence |
|---|---|---|
| Current supplied original plan | Pass;19.211468s; publication, workloads/continuing observer and restoration | results/test-20261104T140427Z/original/ |
| Current supplied packed plan | Pass;14.408092s; same real finite entry check | Same raw root packed/ |
| Existing Native49 tier outcomes | Owner pass;26.666022s; refusal and workload-failure rollback preserved | retained-plan-transport/tiers-status.json |
| Expanded original-input plan | Owner fail;119.735417s; object-66.o bpf_entry_text_location stops before publication | retained-plan-transport/prefix-summary.json |
| Aligned-writer negatives | Actual Native48 register/stack refusals retained; no changed class body executes | ADMITad7876b958 negative-results.csv |

The expanded load reports ambiguous ebpfos_native_entry_functions addresses
0xffffffff81bcc090 and0xffffffffa0203030, then Invalid argument(-22). Core AOT
and the observer module both define legitimate per-image entry metadata. This
is one observed load failure followed by unattempted inputs, not independent
failures for every later object. No publication, workload replacement or
restoration occurs in that failed attempt. Its zero transaction fields are
not whole-image live-replaceability measurements.

Causal limits: history locates the userspace ambiguity guard at SECTION
kernel0cec69632d, with subsequent indexed lookup in af64aef842. The observer
metadata globals predate it in parent8e9139f869b. This identifies the guard's
introduction, not a paired demonstration that compactiona882c117de broke the
expanded input. The failure is exposed by a larger retained cohort. No new
production breaking commit is established. LIVE owns the existing source/
weak-symbol relocation path; no symbol renaming, fixture removal, first-match
choice, target skip or speculative safety relaxation is applied by TEST.

The original prefix scratch was retired. The initial TEST copy preserved
plan rows and object/frame links, but its functions.tsv filter incorrectly
used column0 rather than object column1 and dropped opaque source records.
It also retained full producer entries instead of the owner's target-filtered
entries. Those historical guest outputs remain observations, not exact
source-record reproduction. The old live-prefix-repro is preserved for raw
history or queued readers. The subsequent corrected independent copy is
/workspaces/TEST-inputs/build/live-prefix-records-repro, with exact recorded
sidecar selection, target-filtered entries and the owner-qualified physical-
BPF package. Its current actual function check and rerun are
results/test-20261104T152344Z/receipt-summary.json and rerun.json. No complete
Source products are recreated by this diagnostic.

ADMIT's aligned-writer change supplies an original writable-object requirement,
not allocation/ownership permission. Its class bodies remain refused; no
execution or publication follows. Existing upstream negatives retain actual
Native48 verifier errors. Do not promote those to a Native49 result, a defect
catch or a new verified function. CODEGEN's new report starts paired-image
packaging and has no new functional acceptance receipt to adopt.

Limits: current finite passes do not clear the expanded failure or complete
runtime/full-image acceptance. Snapshot payload/RSS observations are not a
full peak-memory or workload-speed result. Corrected A3/A4 remain pending,
rung3 stays infrastructure-paused and full runtime/live work remains held.
Central TEST log/.rc0 records both actual finite invocations; the separate
expanded-owner-failure intake has .rc1 and explicitly says no new guest.
Completed TEST node scratch is removed; no peer job or input is changed.

Conclusion: supplied original and packed transport preserve the existing
finite AOT function check. The larger input exposes a pre-publication namespace
ambiguity; keep it failed and route its exact reproducer through the commit
record without assigning an unsupported new regression or weakening lookup.

## Kernel source resolution clears loading; native binding remains open, November 4

Question: does LIVE's published source-operand resolution repair clear the
recorded ambiguity without claiming a transaction that has not published?

Setup: TEST reruns the existing make kvm-test/function_check entry check with
the current durable loader built from libbpf7ff91a2b0f, parentLIVEc0c8d20aaf.
The guest remains the matching retained AOT5 image; the libbpf source revision
is not a claim of a rebuilt guest kernel. Run the existing finite original
control, then TEST's initial expanded capsule. Its functions.tsv sidecar
was later found empty from the wrong-column filter; these actual results do
not establish exact opaque-record reproduction. The later corrected-input
check is recorded below. Each guest uses2GiB; there is no full compile, link,
Source replay or duplicate owner job.

| Existing KVM check | Actual result | Raw evidence |
|---|---|---|
| Finite original control | Pass;19.770872s; publication, continuing observer/workloads and synchronous restoration | results/test-20261104T142727Z/finite/ |
| Recorded expanded plan | Fail;80.229128s; Make2/pytest1, entry_prepare bindingENOENT before publication | Same raw root expanded/ |
| Strong/weak/absent source controls | Owner pass;36.555183s; existing Native49 tier/refusal/workload rollback outcomes | source-symbol-authority/tiers-final-status.json |
| Forced legacy weak-source reader | Owner pass on Native49/Native2;26.962854/27.048091s | Same owner empty-native49/2-status.json |

The current expanded guest no longer reports the core/module symbol ambiguity.
Every recorded selected program name appears among actual verified/trusted
loads, and the transaction reports no load pipeline error. Its next diagnostic
is native target entry_prepare: No such file or directory(-2), followed by
image-linkENOENT. The transaction returns-2 before publication; it has no
published/restored entry. Zero publication/restoration-error fields mean
those operations were not attempted, not that a live transaction succeeded.
The finite passing control does not clear this expanded failure.

Causal handoff to LIVE/LINK: this is a newly exposed next barrier after the
userspace namespace repair, not an established new breaking commit. An older
Native2 full AOT attempt already recorded the same named missing target; a
separate Native9 private-holder report also records that name. Those other
cohorts do not isolate the exact cause in the present guest. The existing
binding/component closure must establish the real target and ABI. TEST does
not invent a public prototype, rename metadata, remove the observer, skip a
failed row or change another workstream's code.

The repair leaves supported address-only source operands to the existing
kernel verifier/JIT lookup, preserving source/weak roles. Existing real
controls exercise strong/weak-present/weak-absent inputs and the forced
older-kernel weak path. The intermediate owner tiers-checked failure remains
historical; only its corrected final run supplies the pass above. Source
scalar imports still carry no provider-module identity, so module-only
duplicates and module-shadowed ownership remain unqualified. Host capability
matrix checks are not kernel execution proof.

The initial rerun at140427Z/live-prefix-repro remains historical because
of the later-discovered source-record filter error. Use the corrected
live-prefix-records-repro and results/test-20261104T152344Z/rerun.json for
current checks. The older terminal loader remains separately retained under
TEST-inputs/build/source-symbol-tested-loader for diagnosis; no owner loader
or queued input was overwritten by this correction.

Limits: raw commands, actual guest stderr/stdout, transaction and current
scope are results/test-20261104T142727Z/receipt-summary.json. Central log/.rc2
records the combined failing Make run. There is no whole-image acceptance,
full live-replaceability result, admission total or complete peak-memory
measurement. Corrected A3/A4 and complete runtime/live remain held/pending.
Both TEST jobs ended and their own node scratch was removed.

Conclusion: the namespace load blocker clears and finite replacement remains
correct. The expanded function check is still failed at native target binding;
keep that failure and the exact LIVE/LINK handoff visible in functions.md.

## Guarded callback joins with current shared libbpf, November 4

Question: does the existing guarded callback check retain its load boundaries
and original accepted execution when composed with the newly published source
resolver, rather than only the preceding pinned SDK's libbpf?

Setup: run the existing callback-owner KVM node through make kvm-test with
CALLBACK_JOIN, optional-owner, callback-input and matching unsigned-char
namespace modes. Use VABIe935813cc4's paired frozen baseline/candidate
frontends, the retained namespace-repaired image/BTF, and freshly built
current shared libbpf7ff/exporter. The guest uses2GiB; no full compiler stage,
kernel link or source replay is started.

| Existing check | Actual result | Evidence |
|---|---|---|
| Guarded joins, current shared resolver | Pass;52.391204s outer,51.94s pytest | results/test-20261104T144321Z/receipt-summary.json |
| Original accepted NULL/early-return caller | Executes expected zero/17 results | callback-owner/candidate execution output |
| Joined data callers | Valid producer loads and scalar/NULL/incompatible-target refusals preserved; load-only | callback-owner/data-verdicts.json and raw verifier logs |

Limits: paired frontends are the declared immutable compiler products, not
fresh builds of every current shared header. Joined data does not execute a
Native target, attach or publish a component. The Native-entry EOPNOTSUPP
controls and field-authority successor remain separate refusals. No Linux
admission total, whole-rung acceptance, complete runtime or new per-scope
version proof is inferred. The owner SDK result and this current-libbpf
composition result qualify their respective inputs, not an isolated timing
comparison.

The same IMAGE rung4 A owner retains completed Source0/corpus preparation;
no terminal binding/export/full A receipt exists at this check. IMAGE owns
the sole continuation and pre-B MEASURE handoff. TEST starts no duplicate
full job, restores no archive during live binding, and leaves peer scratch
and the maintainer's rung3 disk pause intact.

Conclusion: guarded callback boundaries and the original accepted execution
remain correct with current shared cold resolution. Raw commands, compiled
controls and central log/.rc0 are retained; the TEST job ended and its own
node scratch was removed. Full A/B and the expanded entry_prepare binding
failure remain open in functions.md.

## Initializer/CU execution regression and optional feature-input qualification, November 4

Question: does the current storage binder preserve its real execution control,
and does the optional machine-feature fix establish a working runtime capsule?

Setup: TEST runs the existing named-alias guest node through make kvm-test,
using current shared VPOINTER4ce49eb871 binder/libbpf sources, the matching
retained kernel/backend and the established encoder. The test includes its
host initializer/CU identity/refusal controls and real verified BPF versus
native-oracle execution through independent map storage. Exact observed
shared-input diff is saved with the run. Reuse LINKf2a53c44f2's completed Source
emission and actual matching Native1 KVM receipts; no complete Source/link
job or peer guest is restarted.

| Check | Actual result | Evidence |
|---|---|---|
| Current initializer/CU binder regression | Pass;86.200773s outer,85.89s pytest | results/test-20261104T145856Z/receipt-summary.json |
| Optional feature input / selected Source emission | Host/current selected emission pass; original missing-file LLVM abort retained despite outer CLI0 | link-runtime-finite-state-20261104/feature-input-failure.json and compile logs |
| Build-only trusted Source compatibility | Real Native1 KVM pass;15.432818s | Same owner build-only-kvm-status.json |
| Descriptor finite capsule | Fails before verification: object extern section for filp_flush missing(-2) | Same owner kvm-missing-private-callee/linked/ |
| State writer finite capsule | Verifier refuses non-writable destination; trusted load/JIT succeeds; publication fails-95 | Same owner leaf-kvm/linked/ |

The feature fix clears inherited foreign feature paths and supplies the
matching optional sidecar only when present in the fresh-image environment.
It invents no CPU features and does not replace required matching capture
when real alternatives need it. The earlier rung4 feature-capture repair
therefore remains valid. Source emission completion here is not a passing
runtime transaction or full-rung KVM result.

Descriptor handoff to LINK/COMPILER: the finite capsule omitted the actual
Source provider filp_flush. Native1 has the native text and BTF; libbpf's
program-object extern-section failure is not proof of a missing native kernel
symbol. Compose the real Source closure through existing components rather
than create a new native boundary or skip the caller. The discarded native-
symbol adapter did not establish that closure and is not retained as a fix.

State-writer handoff to LINK: set_dumpable's original source reaches the
verifier, which reports pointer store: destination is not writable. This
hand-constructed catalog supplies no independent writer-authority proof;
refusal is not a verifier regression or reason to grant permissions. Normal
trusted retry loads/JITs, then publication returns-95. Linked workload equality
and restoration are unexecuted. A speculative context change was removed.
Its current-header call against the old Native1 wire returnsEFAULT; a retained
private diagnostic snapshot of Native1's wire returns the original-95, and a
direct-entry diagnostic returns-2. Native1 disassembly and the publisher's
patch-location requirement support the remaining location blocker; they do
not revive the discarded context hypothesis. No new breaking commit is
isolated by these new finite inputs and older-kernel diagnostics.

Exact existing rerun argv/configs are in
results/test-20261104T145856Z/receipt-summary.json. They use the retained
runtime-finite-state/run.json and leaf-run.json through tools.eval
image-workloads, with new result directories. Raw transactions, source/ABI
inputs and wire snapshots remain owned by LINK. The previous retained
accept-entry transaction stays passed in its own scope. Complete runtime
products remain intentionally retired and require rebuilding after the hold.

Limits: initializer/anonymous allocation identity is host binding proof. KVM
executes the named-array control using independent map storage, not in-place
native/Linux anonymous objects. No whole-class admission, Native promotion,
full runtime or AOT replacement result follows. No measurement counts are
reported. Current retained Source profiles and this shared-source check are
not an isolated header-only performance comparison.

Conclusion: the storage regression and optional-input setup fix qualify their
declared controls. The new descriptor/state capsules still fail and retain
exact handoffs; no source, authority, ABI or patchability exception is added.
functions.md preserves those failures, earlier passes and full A3/A4 holds.
The TEST job is terminal; compiled controls are retained and own node scratch
removed without changing peer inputs.

## Forwarded callback composition and corrected physical-ABI input, November 4

Question: do forwarded callback requirements preserve the checked boundary,
and does a faithful expanded input plus corrected BPF formal metadata publish
the private native target?

Setup: TEST runs the existing callback-owner KVM through make kvm-test with
VABI3a62b3728a paired frozen frontends, matching namespace image/BTF and current
shared libbpf/exporter. Separately correct the TEST-only expanded input after
finding the wrong sidecar column, then run the existing function_check with
LIVE6d63e7e786's retained package from the generic physical-parameter projector.
Each guest uses2GiB; no full source, kernel link or owner job is duplicated.

| Existing KVM check | Actual result | Evidence |
|---|---|---|
| Forwarding-only callback, current shared resolver | Pass;58.266492s outer,54.51s pytest | results/test-20261104T151928Z/receipt-summary.json |
| Correct source records and physical-BPF package, expanded entry check | Fail;104.198938s outer,103.91s pytest; selected program names load, then native entry_prepare bindingENOENT | results/test-20261104T152344Z/receipt-summary.json |

Forwarding-only objects keep their exact checked nullable type. Valid typed
and literal-NULL forwarding cases load; scalar/signature negatives refuse.
No nonnull, target, effects, writer or lifetime fact is invented. Only the
original accepted NULL/early-return fixture executes expected zero/17 values.
New forwarded data remains load-only; no Native callback target executes,
attaches or publishes. This is not new Linux-definition admission evidence.

TEST correction: functions.tsv places object identity in its second column,
while operations.tsv uses its first. The earlier TEST filter used the first
column for both, leaving functions.tsv empty. The old copy also staged full
producer entries rather than the owner's target-filtered subset. The earlier
failed guests are real observations, but the claim of an exact opaque-record
capsule was wrong. Their report paragraphs are corrected in place; original
raw files and old queued inputs are retained. This error is TEST preparation,
not a compiler/verifier regression.

The independent corrected copy follows the actual owner layout: exact image
plan rows, original object/frame links, source records selected by column1,
operations by column0, unchanged authority sidecar if present, and producer
entries filtered by actual target. The fields are checked against the original
producer. Only the recorded object117 uses the already qualified new shared-
projector package; every row and other object remains. Its existing generic
compiler fix applies all retained definitions, not a function-name exception.

That package keeps the source's five logical formals and constant-zero
mapping while BTF now describes four physical BPF formals. LLVM operations,
calls and executable bytes are unchanged; the canonical address result stays
scalar and grants no pointer authority. Actual KVM loads this corrected
package with faithful source records, then returns-2 at native entry_prepare
binding before publication. No expanded workload replacement or restoration
occurs. Zero publication/restoration-error fields are not transaction success.

The matched Native2/AOT5 text exists, but the native BTF lacks a FUNC identity
for this compiler-private body, whose actual DWARF is DW_CC_nocall. Proposed
BPF types do not create a native callable identity or public C ABI. LIVE/LINK
must use the existing real-caller/holder/native-role route; TEST invents no
prototype/address, changes no native BTF and skips no failed row. No new
breaking projector commit is established by this persisting binding barrier.
The owner's unchanged finite AOT control passes separately18.091000s.

The current concrete rerun is results/test-20261104T152344Z/rerun.json and
/workspaces/TEST-inputs/build/live-prefix-records-repro. The older
live-prefix-repro remains historical and is not the exact source-record input
to use next. Both tests are terminal; current raw inputs, outputs and compiled
callback controls are retained, and both own node-scratch roots are removed.
No Source replay, archive restoration, peer edit or process signal was made.

Limits: source-code changes do not retroactively repackage retained rung
artifacts; no active IMAGE input/job was mutated. Its actual packager/objects
remain the identity of future A/B receipts. Full corrected A3/A4, complete
runtime and standalone private publication remain pending; no coverage,
whole-image acceptance or complete peak-memory claim follows.

Conclusion: current forwarding checks pass. With the TEST preparation mistake
corrected and real BPF physical metadata repaired, the expanded function check
still fails at native private binding. The table and commit record retain the
precise current handoff, with the old reproduction claim explicitly withdrawn.

## Checked source arguments and ordinary CALL exception controls, November 4

Question: do retained source requirements remain checked caller obligations,
and does ordinary direct-CALL exception metadata preserve normal execution
without a zero-byte descriptor?

Setup: TEST runs the existing read-only argument KVM node via make kvm-test
with current shared compiler/libbpf and the matching retained Native49 kernel.
The pass handles actual bounded reads, nullable/optional inputs and record
contracts, compares accepted results with their native oracle and retains
invalid-caller refusals. Separately reuse KOPS5b8e36086d's completed normal
native/BPF family and final fresh-map load controls on kernel e8a43f3011.
No full image, Source replay, stopped ablation or second heavy stage starts.

| Check | Actual result | Evidence |
|---|---|---|
| Current checked source/read-only arguments | Pass;59.899330s outer,59.10s pytest; accepted values7/9/12/7, invalid callers refuse | results/test-20261104T154836Z/receipt-summary.json |
| Ordinary protected CALL normal execution | Owner native/BPF paired outputs agree and guests complete | results/kops-call-exception-20261104/family/ |
| Final SYSCALL/component exception controls | Expected load/refusal outcomes with JIT bytes on accepted loads; load-only | Same owner controls/ and controls-fresh-map.log |
| Actual native CALL fault delivery | Untested | Owner call-exception-config.json |
| Non-always-on interpreter fallback | Source-audited only; tested image always enables JIT | Same owner configuration |

VPOINTER87791be510 retains mandatory exact memory extents before lazy callee
extraction and through the existing contract consumers. They remain caller
obligations: no LLVM nonnull assertion, pointer/writer/lifetime capability or
Native promotion. Optional/NULL-sensitive paths, unknown callees and special
address spaces remain excluded where appropriate. Its separate production
root replay is load/refusal evidence, not new Linux-root execution or an
isolated whole-image admission result.

KOPS retires the zero-byte fault_call descriptor. The existing verifier-visible
branch carries EX_TYPE_UACCESS before the real ordinary CALL; both successors
are checked, and recovery uses the state before that CALL. The exception
entry covers the CALL instruction, not faults inside its callee. Existing JIT
CALL emission and exception recording add no dynamic check, helper, counter
or stack slot. Invalid recovery/entry/CFG and missing-provenance controls stay
refused. Actual exception delivery remains untested and is not promoted from
normal execution/load-only success. The initial controls used a shared map,
triggering retained exclusive ownershipEBUSY; the final per-admission fresh
maps reach the intended refusal. Earlier object-path setup errors also remain
historical and supply no new function verdict.

The BTF metadata refresh caught a separate compile integration defect:
VPOINTER4ce49eb871 introduced ELF::ET_EXEC in initializerReference. When libdw
has supplied the C ELF macro, it expands into ELF::2 and metadata compilation
fails. KOPSa9b00501bc uses the existing namespace's unqualified spelling, so
the same executable-image comparison works with or without the macro. Current
metadata helpers compile; allocation identity, byte-validation order and
memory authority do not change. The original failure log remains under
kops-call-exception-20261104/e9/metadata-compile-macro-collision.log. This is a
closed compile-only integration failure, not a new verifier/KVM admission.

Infrastructure: the existing maintainer guard directly records rung3
resumption15:40:01; TEST sends no signals. That replaces its pause status,
not its pending A/B. LINK9806e57ab9 archives the historical expanded
link-inputs/autobind root while retaining current NUMS runtime/finite inputs
and exact dependency-restore directions. An old path/success receipt does not
imply retired files exist; no bulk restore is done. CODEGEN3bf84ec737 reports
common preparation/cleanup, not a new functional boot acceptance. Full
runtime and corrected A3/A4 remain separately held/pending.

KOPS68f67f408a subsequently publishes the completed composed Native49 E9
load replay on frozen main a9b00501bc and candidate kernel e8a43f3011.
Raw cp_new_stat loads in the trusted tier; its normal-verifier first refusal
is now bpf_ebpfos_kop_fault_store64 registration rather than the retired
fault_call descriptor. This retains its actual CALL/callee body but does not
establish verified execution or actual native CALL fault delivery. The
export commands exit nonzero: the existing acpi_ex_add_table diagnostic still
cannot resolve _acpi_module_name.19054 and has no completed trusted fallback.
The same unresolved class existed in the paired earlier result; the source
address resolver now exposes kernel ldimm64 ENOENT instead of earlier
userspace ESRCH. No newly breaking compiler/verifier commit is isolated.
TEST retains the actual failure and load-only success separately rather than
labelling the whole replay passed. Exact rows, kernel/config scope and owner
rerun commands are in results/test-20261104T162013Z/owner-receipts.json;
central 20261104T162013Z.log/.rc1 records this owner failure intake, not a newly
executed TEST guest. Corrected A3/A4 and B remain pending and no unchanged
check, full Source replay, heavy stage or peer job is duplicated.

Limits: current readonly body execution, candidate CALL fixtures and cold
metadata compilation prove their declared inputs only. Retained rung
objects/engine are not retroactively regenerated by new source commits.
No Linux-definition counts, coverage, full-rung/runtime acceptance or new
opcode conformance claim follows. Exact commands, initial failures and scopes
are in the TEST receipt. The job is terminal, compiled controls retained and
own node scratch removed; no peer input or job is changed.

Conclusion: checked source obligations retain positive execution and invalid-
caller refusal, and ordinary CALL controls pass in their tested scope. Fault
delivery and interpreter execution stay open; full A/B and standalone private
publication remain pending in functions.md.


## Repaired finite AOT rollback and state-writing runtime, 2026-11-04

Question: do the repaired retained provider identities support actual live
replacement and rollback under a continuing workload, and does the new
state-writing Source runtime check exercise native-equivalent kernel effects?

Setup: TEST uses the existing function_check through make kvm-test, current
shared runner/libbpf, retained AOT5 and LIVE's corrected holder runtime plan.
The guest uses 2048MiB; no Source replay or additional heavy rung stage runs.
LINK's completed matching Native1/Source syscall comparison is adopted from
its terminal raw receipts without duplicating unchanged guests.

| Check | Result | Raw evidence |
|---|---|---|
| Repaired finite real-AOT entry transaction | Pass,92.359198s outer/91.26s pytest | results/test-20261104T161149Z/receipt-summary.json |
| Continuing observer and workloads | Replacement visible; original results and BusyBox/virtio agree before/during/after | same run aot-entry/ |
| Synchronous rollback | Successful receipt; checked entry bytes restored exactly | same run aot-entry/run/ |
| Original state-writing runtime syscall | Trusted execution, publication/detach and native state effects pass,14.991299s | results/link-runtime-closure-20261104/shared-probe-kvm/ |
| Rung4 full binding | Pass,4359.844615s; same full KVM export remains active | results/rung4-isolation/full-source/compile-04-isolation/3-status.json |

LIVEc204ac19aa repairs the observed retained-provider callback collision:
independently packaged scalar externs had the same LLVM spelling despite
distinct original native-target annotations. Normalizing those existing
identities before provider linking retains the sort comparator rather than
merging it with the publication callback. The passing input composes actual
private holders; it invents no callable native ABI. TEST's earlier corrected
standalone entry_prepare capsule remains a distinct failed binding route,
not the input used for this pass. Full source/per-scope acceptance is open.

LINK9a921fadca selects the original UNITS/Source __x64_sys_umask body. The
normal verifier refuses native sequences and the existing trusted retry
loads/JITs it. Actual syscall-slot publication succeeds; previous-mask return,
high-bit discard and created-file mode agree with native. Detach succeeds.
This does not repair standalone set_dumpable's missing patch location, prove
all sibling inline holders, or independently audit restored syscall-table
bytes. The descriptor Source-closure failure also remains separate.

Limits: this finite holder pass is not complete-image or per-view acceptance;
Native2's per-view prerequisite failure is unchanged. Corrected A3/A4 remain
pending, with rung4 binding now terminal and export ongoing. Initial export
QEMU804214 has advanced to a later batch under the same controller; PID
turnover alone is not a crash. No complete A/B or MEASURE result is inferred.
Complete A and the required MEASURE comparison still precede B.

Conclusion: repaired finite AOT replacement/rollback and the original finite
state-writing runtime syscall have real passing KVM witnesses. The central
function table retains their exact scope and outstanding complete-image
checks. TEST's job is terminal and its own scratch is removed; no foreign
input or running job is altered.


## Matched source-record readers on the retained scoped image, November 4

Question: does the current source-copy receipt format preserve real scoped
selection, shared data and rollback on the retained component-AOT image?

Setup: use the existing per-scope function_check through make kvm-test,
current shared preparer/libbpf, retained component-AOT image and its BTF,
and the original compiler/codegen inputs. Each guest uses2048MiB. The
writer's new target-qualified prefix and its paired reader are LIVE46a23c58a4.
Only TEST-owned reader builds and invocation settings change; no foreign
source, kernel, canary assertion or ordinary call path is edited.

| Input pairing | Result | Raw evidence |
|---|---|---|
| Current writer and retained old reader | Fail,15.134227s: invalid JSON scope_record | results/test-20261104T164618Z/ |
| Current reader built against current public UAPI, older retained image | Fail,12.199437s: publication EFAULT(-14) | results/test-20261104T165107Z/ |
| Current reader with captured public interface and compatibility initializer | Pass,10.353247s outer/10.07s pytest | results/test-20261104T165453Z/ |

The first guest's controller returns0, but the old reader writes the new
target literal followed by tab/null as opaque JSON. The host cannot accept
that transaction receipt, so the whole function check fails. Keeping the
new reader fixes that format mismatch but building it with today's public
header does not match the older kernel. TREE66de86a57 removed the scoped-
function-record discriminator on November3; the retained image predates it.
Its original public bpf_kernel_rule.h from that commit's parent defines the
bit the older kernel requires. The existing conditional initializer supplies
it only for that header profile; current headers keep the reserved field zero.
No private ABI is guessed and no verifier/publication assertion is waived.

The final KVM run parses valid target-specific receipts. Verified publication
and restoration, continuing container selection/switch/rollback over shared
lower-file pages, BPF identity restoration and no-warning checks all pass.
LINKbd70a71289 then publishes the exact conditional initializer tested as a
foreign draft: its committed patch equals the saved tested patch. TEST does
not commit that companion. The explicit compatible-reader override, original
public header, binaries and build argv remain durable under TEST's existing
build root and the raw run directories. Failed generated plans/receipts and
both incompatible readers remain reproducible; only completed own scratch
is removed. docs/testing.md records the working selector.

Related completed owner KVM evidence is adopted without duplicate guests:
LIVE46a23c58a4 passes finite real-AOT replacement/rollback with newly prepared
metadata63.434305s and legacy metadata14.472343s; its target-specific receipt
transaction controls pass21.713004s. Required-holder catalog/preparation is
not an executed full-source transaction, and baseline optimization inputs
remain absent. LINKbd70a71289 passes mixed-tier Native1 runtime11.426322s
using staged gzip snapshots after producer retirement: bound syscalls publish,
state effects match native and detach succeeds; unbound loading stays separate.
IMAGE9fc08c3226 explicitly requests12GiB for every AOT export CLI. Its same
canonical batch waits below the threshold, then real KVM launch/export0 and
completed collection qualify that resource path. No reservation/OOM immunity
or complete rung-A result follows from this batch. Exact scopes/receipts are
in TEST165453Z/{owner-receipts.json,export-memory-owner.json}.

Limits: the passing scoped input is the retained component-AOT configuration,
not full Native2/AOT5 source scope. Those per-view prerequisites, corrected
A3/A4, complete runtime closure and the required pre-B comparison remain open.
The initial failures are input/consumer mismatches; no newly breaking compiler
or verifier commit is isolated. Resource and full-image holds are unchanged.

Conclusion: the current receipt writer/reader and matched legacy public
interface pass the actual per-scope function check. The central table retains
both failed pairings separately, records the published compatible companion
and preserves all complete-image limitations. All TEST jobs have ended and
own node scratch is removed.


## Conditional callback/count KVM qualification, November 4

Question: does the new checked callback/count relation preserve NULL-at-zero
inputs while rejecting invalid callers and retaining executable behavior?

Setup: the existing required-callback KVM check runs through make kvm-test
on the matching VABI candidate kernel0b258056ca, with its fixed paired
production frontends and current shared test/libbpf. The guest uses2048MiB.
Exact paths/argv are results/test-20261104T170200Z/command.json.

| Check | Result |
|---|---|
| Existing paired callback/count KVM | Pass,25.942740s outer/25.39s pytest |
| Valid and malformed caller protocols | Expected typed-caller loading and NULL/nonzero/scalar/metadata refusals |
| Zero-count caller execution | Expected zero result; execution driver returns0 |
| Paired executable sections | Identical |

The relation composes through ordinary typed calls and physical ABI slots,
preserving the original explicit narrow-count conversion. It is checked
metadata rather than an unconditional LLVM nonnull assumption, and grants no
pointer ownership, field write, target set, effect or lifetime. The source
rule is generic; no function-name exception is added by TEST.

Limits: accepted nonzero-count Native callbacks are load controls here, not
executed workloads. Component publication, full-rung A/B and canonical root
admission are not established. The owner still records the callback-data
referenced/trusted successor for uart_console_write. No coverage numbers or
new canonical gain is inferred from the fixture.

Conclusion: the current conditional input protocol passes its existing real
KVM load/refusal and zero-count execution check. The function table records
that scope. Commands, compiler controls, receipt summary and raw guest output
remain under results/test-20261104T170200Z/; central170200Z.log/.rc0 is terminal.
Own completed scratch is removed and no foreign source or job changed.


## Current verifier protocol, opaque fields and source-copy fidelity, November 4

Question: does the new candidate kernel retain the production verification
protocol, and do the current metadata changes preserve checked memory access
and source-copy evidence during actual AOT replacement?

Setup: the existing production function check runs through make kvm-test
on VABI's matching0b258056ca candidate with current compiler tools/libbpf.
The same candidate runs the current readonly/type fixture. The separate
AOT entry check uses the exact retained required-holder plan and its matched
AOT5 configuration. All guests use2048MiB and run sequentially. Exact command
records are results/test-20261104T170616Z/ and test-20261104T171059Z/.

| Check | Result | Evidence |
|---|---|---|
| Production extraction/lowering, plain refusal, tagged verification/execution | Pass,95.034096s outer/94.72s pytest | TEST170616Z |
| Current finite AOT source-copy fidelity and replacement/rollback | Pass,152.090s pytest | TEST171059Z/aot-entry/ |
| Current opaque-field/readonly positive execution and invalid callers | Pass,63.300s pytest | TEST171059Z/readonly-argument/ |
| Repeated-output staged runtime after producer retirement, owner KVM | Pass,17.511561s | results/link-runtime-reprepare-20261104/ |
| Optional absent-frame runtime manifest, owner KVM | Pass,22.6727s | results/link-runtime-frame-sentinel-20261104/ |

The production source body verifies and returns7, matching separate native
execution; the untagged input refuses and runtime scope/member assertions
pass. This candidate does not expose the diagnostic-arm sysfs parameter, so
the earlier E10 arm0 evidence stays separate. The executed route is normal
verification, without trusted/native fallback.

VPOINTER41c15d7b6c retains a loaded pointer's nominal identity for comparison
or forwarding, while every accessed layout and incoming containing record
remains fully checked. The current fixture includes opaque and unused
pointees, changed accessed/incoming layouts and an incomplete native
intermediate. Instruction-preservation checks, positive readonly/nullable/
record execution and invalid-caller refusals pass. It grants no nonnull,
trust, writer, lifetime, byte-span or effect privilege and establishes no
Linux-root execution/admission gain.

LIVEaeeb55cd07's existing function check compares the actual supplied source
scopes, reasons, multiplicity and target bindings with this transaction's
receipt. Those assertions and continuing source/BusyBox/virtio workloads
pass; publication and rollback succeed, and the observed entry bytes restore.
Transport fidelity does not make historical C identities valid. Stale root
owner metadata and missing original optimization inputs still prevent a
full-source/all-copy claim; no old mangled spelling is decoded as a repair.

Completed LINK47dd4e5045 and266c33241b KVM receipts are adopted without
duplicate guests. Re-preparation replaces obsolete staging links while
preserving an input already local to the output. The frame fix excludes
only the optional dash sentinel from guest files, preserving image.tsv and
real frame tables. Native1 verified/trusted syscall publication, native
state/file-mode parity and synchronous detach pass. Private loading stays
load-only; no independent post-detach table-byte audit is claimed.

Limits and conclusion: the current finite protocol, type and source-evidence
checks pass. They do not establish complete runtime closure, full-source
per-view replacement, corrected A3/A4 or new coverage numbers. The combined
TEST171059Z invocation takes218.511215s outer/217.71s pytest. Exact generated
controls, actual source sidecars, raw output and summaries remain durable;
central logs/rc are terminal and own completed scratch is removed.


## Callback data and current direct-source record tests, November 4

Question: do the updated callback/data and nominal-record rules retain checked
callers, and can the existing source-environment check execute the current
compiler's actual C entry without an obsolete synthetic-caller assumption?

Setup: paired immutable VABI callback-data frontends use their matching
0b258056ca kernel/BTF. The current readonly/indirect-object fixture uses that
candidate; the record environment check uses matched Native1 BTF/image,
which includes its required anon_inode_getfile/try_module_get declarations.
All checks run through make kvm-test; guests use2048MiB, sequentially.

| Check | Result | Raw evidence |
|---|---|---|
| Callback/count-data callers and zero-count execution | Pass,14.129s pytest | results/test-20261104T173549Z/required-callback/ |
| Record fixture on minimal BTF | Fail before KVM: try_module_get prototype absent | TEST173549Z/fixture-btf-diagnostic.json |
| Matched Native1 with old fixture adapter | Fail before KVM: obsolete synthetic-caller assertion | results/test-20261104T174131Z/ |
| Matched Native1/current direct-source adapter | Pass,26.412409s outer/26.12s pytest | results/test-20261104T174826Z/ |
| Current indirect-object/readonly control | Pass,53.842320s outer/53.53s pytest | results/test-20261104T175105Z/ |

The original mixed invocation returns Make2 despite its passing callback
case; its failed record setup is retained. Matching the native declaration
profile reveals a second old test assumption. VERIFIER4127ab9a92 replaced
the synthetic load caller with the actual C entry on October31. The helper
was still asserting that a removable __wk_load_test_ function existed.
TEST removes that obsolete adapter operation and changes only the emitted
source entry's fixture section. It preserves all source bodies, prototypes
and metadata, and keeps the existing instruction-identity, verified result17
and untrusted-to-trusted argument refusal assertions. No product/compiler/verifier
rule or ordinary Linux call path changes, and no test item is added.

VABI6ed5d38d5b's data contracts admit their expected typed callers while
retaining scalar/prototype/role/NULL-data refusals; only zero-count controls
execute and return0. No Native callback executes. Current indirect-object
controls after VPOINTER6b3831b644 retain nominal metadata while rejecting
invalid layouts/callers and executing the existing positive bodies. They
grant no nonnull, write, byte-span, lifetime or effect permission.

Completed owner evidence is retained in TEST175105Z/owner-receipts.json and
kops-owner-receipts.json. ADMIT2543efbc9d's fixed Native49 source-class loads
retain the corrected avg_vruntime and __kfifo_skip_r admissions. The same
sha256_blocks_generic loader Killed remains in both arms without a verifier
log; it is inconclusive, not a new verifier rejection, native exception or
a fully passing class. No changed Linux writer body executes in that record.

KOPSb28fee7a99 retires the old regular fault-store status wrappers in favor
of ordinary ST/STX/MOV semantics. Actual native/BPF normal CASE outputs agree
for register/immediate stores and protected-CALL regression; both guests
finish, and expected load/refusal/JIT-structure controls pass. Actual induced
page-fault delivery, NTSTORE and a full current-main kernel composition stay
unqualified. KOPS1b9b57c3e5 fixes the separate full-frontend dispatch: missing
bpf.asm previously caused unsupported {r1} before any guest load. Its marker
ablation still reproduces body error8. That is host codegen evidence; the
focused family backend does not substitute for a new composed Linux replay.

LINKd64ab18440's final shared-preparer replay KVM passes8.716918s, with bound
syscall/native state parity and synchronous detach. Nonempty operations and
authority sidecars, empty-plan retirement and preservation of legacy producer
metadata are host-only controls; the finite guest's sidecars are empty. This
supplies no real operations-table replacement or complete-runtime result.

Limits and conclusion: the current direct-source test adapter, callback data
and record interfaces pass their real KVM controls. Original setup/adapter
failures and their exact rerun commands remain separate. Current field/protocol
checks do not establish canonical gains, full A/B, historical C identity or
complete runtime/per-view source acceptance. Own jobs are terminal and own
scratch is removed; original generated controls and failed packages remain.


## Complete canonical rung4 A and the Native1 global publication failure, November 4

Question: has the canonical isolation-rung production compile-to-load run
finished, and does the finite Native1 runtime also pass global entry linking?

Setup: IMAGE's sole resumed A uses retained Native37/global-VAR Source, the
qualified compiler/UNITS profile and shared packager, target/pool binding and
matched native-entry engine44/RUNG2 exporter. Successful Source0 is reused,
not replayed. The separate LINK test uses the captured Native1 kernel/base
f92b76f8f, its matching loader/UAPI and retained verified/trusted bodies,
with2048MiB native and linked guests. TEST adopts the completed owner KVM
receipts; it starts no duplicate full stage or guest.

| Function check | Result | Evidence |
|---|---|---|
| Rung4 production A | Pass,34707.120312s resumed continuation | results/rung4-isolation/full-source/A-status.json |
| Rung4 full matched KVM export stage4 | Pass,8610.550793s | compile-04-isolation/4-status.json under that raw root |
| Full final export handoff | Manifest published; transport failures empty; no pipeline_bug in completed load receipts | TEST181313Z/rung4-A-receipt.json |
| Rung4 B | Pending MEASURE comparison and IMAGE build/boot | No B-status receipt |
| Finite Native1 GLOBAL runtime | Fail,13.801098s; entry_link publication ENOENT(-2) | results/link-runtime-global-entry-20261104/ |

The A pass qualifies this exact canonical compile/admission/export cohort,
not a new current-main Source/JIT composition, all-verified disposition,
whole-design proof or boot. No definition counts are reported. MEASURE must
compare its actual per-definition results with published rung2 before IMAGE
starts B. The manifest, actual command chain, stage receipts and load-log
scope are retained in results/test-20261104T181313Z/rung4-A-receipt.json.
Corrected rung3 remains a separate maintainer-paused continuation.

The global runtime failure is after successful retained body loads and
target resolution. Global entry_link publication is attempted and returns
ENOENT before the workload, with no publication or restoration success.
Native1 disables FUNCTION_TRACER and has no defined native entry-reservation
tables. Those observations fit an absent global patch location; the exact
failing kernel branch is not instrumented. The vmlinux BTF opener already
returns0, so changing that argument is not a repair. This is not a compiler,
verifier or JIT failure, and no new breaking source commit is isolated.

Prior cgroup kernel_rule syscall-view passes remain valid for their own
mechanism; they do not qualify the failing global route. LINKe7976c2f61 owns
this input/mechanism blocker. Exact failure, captured-kernel evidence and
original rerun argv are results/test-20261104T181313Z/global-runtime-failure.json;
central181313Z.log/.rc1 carries this failed owner intake alongside the separate
passing A. Rebuilding a coherent comparison still obeys the stated full-run
and shared-headroom holds; TEST invents no padding or tracing mechanism.

Conclusion: canonical rung4 A is terminal and ready for MEASURE's pre-B
comparison. B and full runtime remain open; the Native1 global entry check
is explicitly failed in functions.md. This intake changes no foreign input
or running job and supplies no unexecuted boot/publication claim.


## Scalar callback control and fresh-Source native ABI failure, November 4

Question: does the extended scalar-record callback contract retain checked
callers, and does the freshly lowered original Source finite cohort publish
against its captured native interfaces?

Setup: TEST uses the existing required-callback KVM check, immutable paired
scalar-record frontends and their matched0b258056ca kernel/BTF. LIVE's separate
completed test uses original Native2 modules, current shared lowering and
packaging, the unchanged finite selection and AOT5. Both use2048MiB guests.
No full Source/kernel replay or duplicate failing guest is started by TEST.

| Check | Result | Raw evidence |
|---|---|---|
| Scalar callback-record caller/refusal and zero-count execution | Pass,20.384377s outer/20.08s pytest | results/test-20261104T182257Z/receipt-summary.json |
| Fresh original-Source finite AOT replacement | Fail,92.789981s; EPROTOTYPE(-91) before publication | results/live-scope/current-rungs/fresh-source-roots/ |
| KOPS composed ordinary-store replay after producer dispatch repair | Actual trusted load reaches separate REP registration refusal | TEST182257Z/kops-composed-owner.json |
| Required rung4 pre-B comparison | Published by MEASUREbec2cc2e8a | experiments/measure/rungs/04-isolation/2026-11-04/ |

VABI5ca99202e0 retains exact complete scalar-record data ABI independently of
pointer-bearing storage. Expected typed/scalar/prototype/role/nullable-
forwarding results pass, and zero-count callers return0. No Native callback
executes. This supplies no effect, lifetime, field-write, target closure or
canonical admission claim. The fixed paired frontend/common-kernel scope is
not a full current-main kernel composition.

LIVE6c2becbf2d's fresh original Source corrects its old root-owner evidence.
Its bodies load, but the actual transaction refuses incompatible native
interfaces before publication. For the diagnosed cell_native_prefix, original
and fresh LLVM plus Native2 machine code use a scalar32 third argument;
resident Native2 BTF and the older passing replacement describe a pointer.
Fresh scalar metadata must not be changed back to the old pointer merely to
pass. Generic physical-ABI metadata/entry binding needs repair; the other
logged interface names have no individually inferred cause. No new breaking
compiler/verifier commit is isolated from this changed input and old capture.

There is no publication, workload-through-replacement or restoration pass
for that fresh cohort. Earlier retained-input workload passes remain their
own evidence and do not qualify this input or correct its resident Native
ABI. Original optimization witnesses and other holder gaps remain separate.
The exact durable failed plan and original command, with the necessary
replacement of retired node paths for rerun, are retained in
TEST182257Z/fresh-source-live-failure.json. The central owner-failure intake
is recorded there. This commit record routes the ABI blocker to LIVE and
the existing native ABI/binding owners, without inventing a private prototype.

KOPSb2dbb1de49 now supplies the formerly pending composed load replay after
the bpf.asm producer fix. cp_new_stat loads as trusted and its normal first
refusal advances from retired fault_store64 to fault_rep_movsq registration.
That is not new canonical verification or changed-body execution. Existing
unresolved-symbol failures, actual page-fault dispatch and NTSTORE limitations
remain; the whole replay is not promoted to a passing full cohort.

Rung4 canonical A remains terminal with its matched full export, and MEASURE's
required comparison is now published. TEST repeats no counts or measurement.
IMAGE still owns B; no boot pass is inferred. Native1 GLOBAL publication
ENOENT, corrected3 and full runtime/per-view source acceptance remain open.

Conclusion: the scalar caller control passes; the fresh Source live cohort
is explicitly failed before publication. The function table keeps these
inputs and outcomes separate. Commands, compiler controls, failure evidence
and summaries are durable, and own jobs/scratch are terminal/removed.


## Corrected rung4 AOT boot and native ABI producer control, November 4

Question: does the completed rung4 compilation produce an AOT image that
boots with the native functional outputs, and does the shared native producer
describe promoted private formals using their physical scalar ABI?

Setup: adopt IMAGE's sole existing production B retry after the published
MEASURE pre-B comparison and pool-binding repair698f925af7. The retained
Native37/global-VAR Source, qualified compiler and matched export remain
unchanged. Actual native/AOT KVM guests use2048MiB and identical BusyBox,
virtio console/block, network, filesystem and isolation workloads. Separately,
LIVE1d7c47093f runs the existing native-record-extent KVM control with1024MiB,
including before/after private-formal BTF assertions and actual native/BPF
layout-expression execution. TEST starts no duplicate guest or full producer.

| Check | Result | Evidence |
|---|---|---|
| Corrected rung4 production link | Pass,294.139568s | results/rung4-isolation/full-source/link-04-isolation/0-status.json |
| Corrected rung4 B | Pass,308.088780s; native/AOT functional outputs match | results/test-20261104T184051Z/rung4-B-receipt.json |
| Shared native ABI producer control | Pass,77.721000s; physical scalar BTF and verified execution | results/test-20261104T184051Z/native-abi-owner-receipt.json |

BusyBox, console bytes, block data, virtio-net/TCP/Unix, ext4/overlay/proc/sysfs
and cgroup/namespace stdout/stderr and exit statuses agree. Initial rung4
B final-link failure remains retained separately; its normal production retry
now passes after the generic existing pool-binding repair. Completed A remains
unchanged. Current functions.md records both A and B as passing for this
retained cohort. No coverage or new all-verified claim is made.

Limits: these are exact retained inputs, not regenerated current-main kernels.
The native producer fix changes metadata through existing private-parameter
normalization, not ordinary-call instructions or stale ABI compatibility.
Native2/AOT5 resident BTF remains unchanged: the fresh-Source EPROTOTYPE
publication attempt still fails. Native1 global entry ENOENT and corrected
rung3's incomplete replay remain separate. No full runtime/replacement/rollback
acceptance follows from focused layout execution or rung4 boot.

Conclusion: corrected rung4 A/B now pass. The native ABI producer control
passes while coherent native/AOT regeneration and remaining live binding
failures stay open with their existing owners. Own TEST jobs are terminal,
scratch empty; TESTCUT and foreign drafts are untouched.


## Callback requirements across source branches, November 4

Question: does the shared callback-input proof retain mandatory calls made
at different sites on returning source branches while preserving invalid
caller refusals and the zero-count path?

Setup: existing required-callback KVM check after VABId3b4302c86, paired
callback-call-union production frontends and their matched retained count
protocol kernel/BTF. Current shared runner/libbpf,2048MiB guest; no duplicate
Source, kernel build or full rung export. Own generated control inputs are
retained in the raw compiled-controls archive before terminal scratch cleanup.

| Check | Result | Evidence |
|---|---|---|
| Existing callback load/refusal and zero-count execution KVM | Pass,28.928729s outer/28.15s pytest | results/test-20261104T184435Z/receipt-summary.json |

Both paired load drivers and the execution driver exit0; the existing
assertions preserve typed-caller, prototype and qualifier refusals. Only
zero-count paths execute: no Native callback execution is claimed. This
qualifies the focused paired profile, not a current-main kernel rebuild,
whole-image admission gain, binding/effect/lifetime permission or full runtime.
No failure handoff is needed for the passing check.

The aggregate AOT-boot function row is aligned with the already captured
terminal rung4 B pass. Retained rung1-4 A/B passes stay separate from fresh
rung1/corrected3 incomplete replays; global Native1 ENOENT and fresh Native2/
AOT5 EPROTOTYPE remain failed. Per-scope code/inputs did not change, so its
existing matched component pass is retained without another guest.

Conclusion: the branch-union callback check passes; canonical acceptance
and open publication failures keep their existing scopes. All own jobs are
terminal, own scratch removed and foreign edits untouched.


## Current typed fields, production protocol and AOT rollback, November 4

Question: do current shared compiler/type changes retain checked execution,
and do actual AOT entries restore through both the normal workload and
reported workload errors?

Setup: existing make kvm-test runs current readonly/type and production
protocol checks against the matched retained VABI count-protocol image, plus
the configured real AOT5 replacement check on the retained holder plan.
Guests run sequentially with2048MiB; memory preflight reports25GiB available.
Generated own control inputs and raw guest receipts are retained before own
terminal scratch cleanup. Foreign working edits are preserved. Completed
LIVE/KOPS/TREE controls are adopted without another full producer or guest.

| Check | Result | Evidence |
|---|---|---|
| Current finite AOT-entry workload/publication/rollback | Pass,91.210s pytest | results/test-20261104T192053Z/receipt-summary.json |
| Production compile/verify/execute | Pass,90.833s pytest | same receipt; default-scope-compiler raw |
| Current coalesced-field/readonly argument KVM | Pass,39.536s pytest | same receipt; readonly-argument raw |
| LIVE workload exit7 and SIGTERM rollback | Pass,17.393210s owner job | results/live-scope/current-rungs/workload-rollback/ |
| Existing native/AOT producer physical-formal KVM | Pass,99.68s pytest | results/live-scope/current-rungs/aot-native-physical-abi/kvm.log |
| KOPS matched REP normal/load and instruction/fault controls | Pass within recorded scopes | archive/experiments/koperation/2026-11-04/rep-config.json |

Combined TEST make exits0 in231.656389s. Plain production input refuses;
native/tagged executions return7 and the tagged program verifies. The prior
E10 diagnostic arm is absent from this retained candidate, so no new ablation
claim follows. Typed-field positive executions and invalid-caller refusals
pass after VPOINTERca226ae7c5.

The finite AOT transaction has no publication/restoration errors and restores
all linked entries; continuing-worker, output and source-copy fidelity checks
pass. Separately, LIVE04aae4788c keeps the image-link owner alive while its
workload exits7 or receives SIGTERM: per-target receipts and exact original
entry bytes show successful restoration, with external worker observations.
This does not test abrupt owner death or crash recovery.

LIVE6347fe2dfe reuses private-formal normalization in the AOT native producer;
its existing real layout-expression execution and physical-scalar BTF checks
pass. The whole host/KVM job takes592.344109s, separate from99.68s pytest.
Resident Native2/AOT5 was not regenerated. Whole-object finite publication
qualifies the earlier non-cell verified-load warnings, but the retained fresh
bulk input still aborts at cell_native_prefix's actual scalar versus old
resident-pointer ABI mismatch. No stale compatibility relaxation or complete
C-definition/copy claim is made. Native1 global publication ENOENT also remains
failed.

KOPSb52bec9a69 paired REP execution and load/refusal controls use the matching
new descriptor ABI. Its injected page-fault diagnostic compares instruction
and fixup behavior with verification bypassed for deliberately invalid
addresses; this is not verified Linux-body fault execution. Recompile/rebind
for the descriptor change. Machine-check, user-range SMAP and general
termination remain outside this diagnostic. TREE640e2ce7bf existing real KVM
reader variants qualify shared link-unit builder reuse, not full corrected
rung acceptance.

Conclusion: current focused compiler/type and retained finite replacement
checks pass. Retained rungs1-4 A/B remain accepted; corrected rung3's separate
continuation has no terminal A/B yet. Per-scope code/inputs are unchanged, so
its matched component pass is retained. No new failure handoff, canonical
measurement or duplicate full run is needed. Own jobs finished and scratch
removed; TESTCUT and all foreign edits are untouched.


## Finite owner-death rollback and callback-address receipt intake, November 4

Question: does actual AOT entry-close rollback survive owner death after
publication, and does source-matched callback-address packaging preserve its
checked boundaries?

Setup: adopt completed LIVE68f49c5f4d real AOT5 KVM with the unchanged
finite original-object plan, continuing workload/worker and read-only QMP
physical text snapshots. Separately adopt VABI9087e2094e paired production
packager KVM on matched retained BTF/kernel. No TEST guest is duplicated.

| Check | Result | Evidence |
|---|---|---|
| Owner SIGKILL after completed AOT publication, physical restoration and independent retry | Pass,10.225884s | results/live-scope/current-rungs/owner-death/ |
| Callback-address paired load/refusal control | Pass,baseline82.81s/candidate20.76s | results/vabi-callback-address-binding-2026-11-04/ |

The killed owner exits137 and writes no final receipt. QMP before/during/
after physical snapshots show the installed JMP and exact original-byte
restoration; loaded-program/fdinfo records match. Continuing source results
and configured workloads agree. A separate later owner writes its genuine
successful publication/restoration receipt. No synthetic killed-owner M4
receipt is created. This tests entry-close rollback after publication, not
every interruption point, complete running C-copy replacement or escaped-code
reclamation. Snapshot pauses preclude a performance comparison.

The packaging control matches original declarations to actual image BTF
function/prototype records, preserving typed caller, prototype and qualifier
refusals. No Native callback executes or Native effect permission expands.

Conclusion: these finite controls pass and close their stated questions.
The retained bulk native ABI mismatch and Native1 global-publication failure
remain open. functions.md records these limits. Raw TEST adoption evidence
is results/test-20261104T192832Z/owner-receipts.json; central20261104T192832Z.log/.rc0.
All owner jobs are terminal; TEST starts no new job or cleanup.


## Shared-header may_goto guest probes, November 4

Question: do the official upstream loop and pointer-walk guest checks still
execute after TREEfd20c7b28b replaces manual kernel-header staging?

Setup: existing make kvm-test selects test_may_goto, current shared runner
and exact repository UAPI header through tests.toolchain.kernel_headers.
The retained matching ptview kernel boots the compiled loop/walk probes.
No compiler, verifier, kernel, workload or test mechanism is changed by TEST.

| Check | Result | Evidence |
|---|---|---|
| Official may_goto loop and pointer-walk KVM probes | Pass,24.270688s outer/22.00s pytest | results/test-20261104T193036Z/receipt-summary.json |

The expected MAY_GOTO_LOOP_PROBE_DONE and MAY_GOTO_BOUND_PROBE_PASS markers
pass through the actual guest runner, retaining the probes' original refusal
and result checks. Generated binaries, guest output and commands are retained.
Arena execution is not claimed: its prepared operation/frontend is absent,
and owner-reported host build parity is separate. These upstream verification/
JIT controls do not establish whole-image or C-definition admission gains.

Conclusion: the affected official guest checks pass. Retained rung1-4 A/B
acceptance remains unchanged, corrected rung3 has no terminal full A/B, and
prior global-publication/fresh-bulk-ABI failures stay open. Runtime/per-scope
code and inputs are unchanged, so their existing scoped verdicts are retained.
No new failure handoff is needed. Own test/publication work is terminal after
pushing this extract; own scratch is removed and foreign edits preserved.

## One-shot host failure handoff and current-main recheck, November 5

Question: which failures of the 04:46Z host run are real, which are new in
which commit, and does the confirmed DEDUP launcher regression still block the
compiler entrypoint?

Setup: the run's own raw extracts (`suite.log`, `pytest.xml`,
`compiler-default.log`, focused parent replays) plus a recheck on main
`78bfdf537f` with the same `/workspaces/.agent-state/full-test/venv`
executables, `--basetemp` under `/var/tmp`, and the parent replay in an
isolated `/var/tmp/live-parent` tree at `23c717dc8d`. Host only, no guest.

| Check | Result | Seconds | Evidence |
|---|---|---|---|
| Direct `venv/bin/lit` executes cases | pass | 9.03 | followup-20261105T0935Z/lit-head-full.log |
| Full compiler lit suite on main | 55 pass, 1 fail of 56 | 897.43 | followup-20261105T0935Z/lit-head-full.log |
| `test-scope-loops` E repeat | fail, exit 3 | 6.49 | followup-20261105T0935Z/lit-head-loops-verbose.log |
| `tools.eval.whole_image` cache suite | 6 pass | 15.80 | followup-20261105T0935Z/cache-suite-head.log |
| `test_current_stages...` on main | fail, two extra blob ids | 111.50 | followup-20261105T0935Z/compile-class-head.log |
| `test_current_stages...` at LIVE parent | pass | 311.95 | followup-20261105T0935Z/compile-class-head.log |

The DEDUP launcher regression is closed: `c9223fe55b` moved
`from tools import toolchain` after the repository `sys.path` bootstrap, and
the exact executable that failed at 04:46 now configures and runs cases. The
whole compiler suite has one failure, the same E repeat refusal text already
recorded in `loops-repeat.log` before the run. `pytest.xml` holds a second
overlapping phase of the same window: its extra nodes pass on current main.

Two real defects remained. LAYOUT `af92f76473` rewrote three whole-image
consumers to `archive/experiments/p-asm-files` while the preparation inputs
stayed live, which raised `PreparationInputsMissing` before any compilation and
import failure in the scoped controller; `3be94e7562` restores the live paths
and keeps both prefixes in the hub/watch key. LIVE `234cd85765` stripped each
codegen object after the `lower/codegen` record had stored it, so the cache
kept the raw and compact bytes of every compiled unit and the retained-blob
subset assertion failed on main while passing at its parent. LIVE
`c0109d0675` moves that strip into the cache store boundary through
`Cache.output_transforms`, deletes the now-redundant consumer strip, and
restates the scratch-loss fixture with the streaming submission window
(`jobs=3`, since `df96a8d2fb` submits only `jobs` units up front). After it the
compiler suite is again 55 of 56 with the pre-existing loop refusal,
`test_compile_class.py` passes 9/9, and each retained source/IR/object has
exactly one blob and no debug sections.

Limits: the parent replay is an isolated-tree host run with the live kernel
headers, not a pristine historical whole-kernel run; the regression matrix and
the guest function checks were not run in this turn (guest checks wait for
rung6 to release the test lock). Two repairs are mine, stated above
(`3be94e7562`, `c0109d0675`); no deleted check was restored.

Conclusion: the launcher regression is closed by DEDUP, both real defects are
fixed and pushed, and no failure from this window remains unattributed. Handed
off with raw evidence; own scratch under `/var/tmp` holds no shared state.

## Stripped-IR comparisons and the loop progress guard, November 5

Question: do the three IR-preservation host fixtures and the remaining lit case
share one cause, and is it a compiler change? `rebaseDebugSubprogram` writes
`ebpfos.source.scopes`/`ebpfos.source.scope.gaps` beside the revised scope
(`bb86fb9528`, 11-03 18:26), and plain function metadata survives
`StripDebugInfo`. All four checks compare a whole module whose only difference
is that bookkeeping, so the three fixtures abort and `scope/loops.cpp` reports
its own emitted contract stale on the repeat pass. `test_readonly_kernel_results`
had already cleared both records (`333ade69fc`), which is the existing
convention; `ebpfos::stripSourceScopeRecords` now holds it in one place and the
four comparisons use it. `166012004a`.

Setup: committed main, pinned kernel `9fd47abf4d`, shared toolchain build
directory. The loops case is not new: `before-lit-failures.log` shows the same
exit-3 refusal for the same command before DEDUP, and the retained old and new
`test-scope-loops` binaries reject the same input pair identically, so no newer
compiler change is needed to explain it. The three fixtures were routed to LIVE
`234cd85765` in the earlier extract; that routing is corrected there.

| Check | Result | Evidence |
|---|---|---|
| Three fixtures before the repair | 3 failed, assertion `executable(*module)==original` / `before==code(*module)` | `followup-20261105T1235Z/ir-preservation.log` |
| Four fixtures after | 4 passed | `followup-20261105T1235Z/ir-preservation-fixed.log` |
| Loop-contract lit case after | pass | `followup-20261105T1235Z/loops-case-fixed.log` |
| Full compiler lit suite | 56 of 56 | `followup-20261105T1235Z/lit-final.log` |
| `test_compile_class.py`, scope and whole-image host tests | 9 passed, 21 passed | same directory |
| Full toolchain build | 148 targets, no new warnings | `followup-20261105T1235Z/toolchain-build.log` |

Limits: this is a host-side metadata-comparison repair; it adds no check and
changes no compiled kernel behavior. The two `aot-view`/`runtime-view` guest
failures stay retained-input limitations (the bundle disables `CONFIG_CGROUPS`)
and `aot-entry` stays LIVE's publication work: `transaction.json` reports
`publication_attempted=true, publication_error=-91, restoration_error=0,
pipeline_bugs=0, linked_entries=0` with 15 verified and 74 trusted loads, the
same EPROTOTYPE class already recorded in the LIVE analysis. No guest run was
repeated here.

Conclusion: one generic convention fixes four host checks, the compiler suite is
green again, and the remaining three guest failures keep their earlier LIVE
attribution.

## 2026-11-19: uncited experiment folder review

The maintainer assigned22 candidate experiment paths for cleanup. A tracked
reference search covered current docs, tools/runtime entry points, analyses
and runs.csv records, followed by the archived raw-result references.
experiment-folder-review-20261119.json retains the per-folder decision.

Nineteen paths are already compatibility symlinks into
archive/history/retired-experiments; their canonical directories contain48
tracked files. The other three hold39 tracked files. Across all22 candidates,
87 tracked files and zero test files are present. Thus this cleanup does not
move22 active test suites. The kfifo-source-closure name has two current
README matches, both naming .build/u-kfifo-source-closures tools rather than
the candidate directory; it is not an import dependency.

All22 lack current docs/runs.csv/analysis consumers at their experiment
paths. Their historical references and raw-result locations are retained.
The canonical directories will move to archive/experiments in groups;
compatibility entry links and pointer READMEs preserve access. No experiment,
test, image or queue job is executed during this cleanup. Kernel/compiler
sources and measurement behaviour remain unchanged.

The22 canonical folders have now moved in six independently pushed groups:
lowering-speed; option-b-load-time; private-copies; four arena histories;
six kfifo histories; and the nine remaining carrier/migration/component
histories. Both the old experiment paths and former history locations
resolve through compatibility links. archive/experiments/README.md indexes
the canonical locations, each with its pointer README.

| Assigned-scope observation | Before | After |
| --- | --- | --- |
| Canonical candidate folders outside archive |3|0|
| Canonical candidate folders in history/retired-experiments |19|0|
| Canonical candidate folders in archive/experiments |0|22|
| Original tracked files retained |87|87|
| Test files in the assigned set |0|0|

Of the87 original files,59 are byte-identical. Twenty-two documentation files
only change archive pointers and relative Markdown paths; six scripts only
change repository-root discovery for the moved layout. Existing Python
parsers and sh -n passed for the affected scripts; original data files were
compared directly with the pre-move Git contents. All rebased Markdown link
targets retain their original lexical destinations. There is no new test
node or behaviour test, and no queue/build/guest job ran.

These are scoped figures, not the maintainer's global295-test or97-QEMU
counts. Compatibility links still appear as directories to a scanner that
follows symlinks; such a scan must distinguish aliases from active canonical
folders. The maintainer records the full before/after figures and final
image-equivalence confirmation in docs/design/engineering.md; KOPS does not
edit that protected design file.

## Environment configuration cleanup, November 19: first batch

The question is whether the existing checks can receive their selected inputs
and modes explicitly, while preserving the frozen compiler, kernel and
measurement calculations. The maintainer's 09:38 assignment explicitly asks
KOPS to record these before/after counts in `docs/design/engineering.md`;
the earlier archive paragraph describes the preceding assignment.

The batch compares source `36986f4bbd` with `57928924c0`. The kernel remains
`7538567c23`; no image, unit or guest is built or started. Existing pytest
arguments carry shared tree/image/tool choices. The existing `--guest-config`
file carries case arguments, selected by node ID, then file, then directory.
The reader lives in the existing guest module, and launchers reuse it. The
three settings removed as dead have writers but no current consuming code:
source cache, static-call BTF and whole-kernel cache policy. The actual image
BTF, feature table, cache arguments and compiled controller interfaces stay.

| Observation | Before | After |
| --- | ---: | ---: |
| Literal `os.environ` occurrences in all tracked Python, including archive/verifier | 468 | 359 |
| Same observation outside archive/history/proto, including standalone verifier | 406 | 297 |
| Distinct `EBPFOS_` source tokens outside archive/history/proto, including macros and old strings | 217 | 178 |
| Scoped `EBPFOS_*` selectors moved to explicit configuration | 35 | completed in the named groups |
| Dead `EBPFOS_*` settings removed | 3 | completed in the named groups |

The 15-group engineering table accounts for 118 selectors and 109 removed
`os.environ` occurrences. These observations use identical pathspecs at both
revisions. The maintainer's 09:38 baseline (227 variables /422 uses) is kept
separately because its original scan method and source snapshot were not
supplied. Matching-line counts are also retained:431 →324 for all tracked
Python, or369 →262 outside archive/history/proto. These differ from literal
occurrence counts; token counts include macros and are not live-variable counts.

Validation uses focused host controls, not a new guest campaign. Job 970,
4 GiB and16 pytest workers, passes three existing items in1.67 s. It checks
the argument/config boundary and the existing measurement path, including
explicit handoff by the static-population and required-call wrappers.
Job971 imports/collects38 affected modules:122 guest items collected, five
host items deselected,8.99 s; zero guest items executed. No test item was
added. All changed recipes were dry-run, including holder discovery with
Native/tool preparation marked old so the dry-run cannot start those stages.

The unchanged L8 and L8b extractors re-derived5 `kvm-10` rows and9
`kvm-on-11` rows from `results/ptview-l8.tar.gz` and
`results/ptview-l8-pcid.tar.gz`. Every original field agrees except the raw
directory prefix, which now names the retained-data extraction directory.
This uses historical fixture cohorts and establishes no new kernel execution
or performance result. Raw extracts, dry-run logs and queue evidence remain
under the store paths in
[the machine-readable record](environment-cleanup-20261119.json).

This completes the named batch, while the repository-wide migration remains
active. Section-metadata fixture selectors, shared transport, receipt and
library choices, compiler environment ABI and guest-controller switches
remain. The frozen compiler interface must keep working; this batch changes
neither that compiler nor any compiled definition. The six measurement
definitions, existing census settings and all verified verdicts are unchanged.

### Section-metadata tool settings, November 19

The next group answers the same configuration question for shared source
preparation: eight tool roles now come from the guest config, and pool
preparation receives the selected compiler and backend directly. Both live
launchers were migrated with the consumer. A shared config writer also keeps
the earlier L8, Linux-source and live-replacement launchers on the same
format. Existing fallback order, skipped-input decisions, native test inputs
and frozen compiler protocols are retained.

From `e963dc884e` to `fb3fb173ea`, the section module changes from 45 literal
occurrences on 42 lines to zero. All tracked Python changes from 359 to 314
occurrences, or 297 to 252 outside archive/history/proto. Host control 972
passes one existing item in 2.35 seconds, including real test-entry selection
and explicit handoff to mocked preparation; it runs no compiler. Collection
973 finds 39 items in 1.28 seconds, executing none. The control recipe was
dry-run with Native/tool/exporter prerequisites marked old. Fourteen retained
L8/L8b rows re-derived identically apart from the raw-directory prefix.

The completed group preserves behavior at its configuration boundary. It
adds no test item, compiled output, guest execution or definition proof. The
machine-readable record retains the two source snapshots and raw paths;
the wider environment migration continues.

### Shared SDK headers, November 19

The obsolete test-tools directory selected a header staging copy. Its only
two live value consumers now take the UAPI beside the same selected shared
libbpf archive. Nineteen other imports were unused. Removing those imports,
the copy and directory startup/forwarding leaves no current consumer of
`EBPFOS_TEST_TOOLS`; historical comparison namespaces and archived code remain
as recorded. No new header, library or build tree is created.

From `baf362981f` to `06d794eebf`, six more `os.environ` occurrences disappear:
314 to308 in all tracked Python, or252 to246 outside archive/history/proto.
Host974 passes one existing item in2.09 seconds and verifies a selected SDK
lookup while rejecting attempted header staging, with the tool locator
mocked. Collection975 finds22 affected guest entries in3.12 seconds and runs
none. Its literal tree argument contains `repository/../store`, resolving to
the existing shared tree; it creates no alternate tree. This is a host
configuration result, with zero new compiler/library/image builds or proofs.

### Legacy producer repair and binding/encoder settings, November 19

Following remaining references in the generated-operation class found a
missed module-storage producer: it still supplied the removed input variable.
It now writes the same guest config and keeps the same constant-result target,
image and selected values337/49. The isolated check helper is importable;
its obsolete preparation dependency is resolved only in the existing build
branch, before build operations. That branch remains unavailable under the
retired interface and was not exercised. A concurrent shared-node run also
exposed the old import blockage; USECASE retained that failure and its passing
follow-ups after `b737c1b859`.

Host976 passes the actual producer-to-consumer handoff with the child launch
mocked (one existing item,2.12 seconds). This removes one occurrence beyond
the SDK batch. Binding and remaining encoder choices then move from startup
environment to explicit config and existing make parameters, preserving the
host encoder fallback, guest default and preparation/count selections.
Host977 passes one existing item in2.21 seconds, stopping before the emitter
and treating any attempted guest as a host-control failure. Collection978
finds eight host items and deselects one guest item in0.44 seconds, executing
none. Both changed make recipes were dry-run only.

The final source snapshot is `0597100139`: all tracked Python has299
literal occurrences, or237 outside archive/history/proto. From the original
`36986f4bbd`, this is169 occurrences removed,60 in this continuation. Selector
counts overlap across caller groups and must not be summed as a unique
variable census. No compiler/library build, kernel/image build or guest run
occurred, and verified-definition counts remain unchanged.

### Explicit export transport, November 19

The existing boot document already names `export_transport`. The workload
runner now passes it directly to guest export generation and through both
owned launcher links, replacing the environment bridge. The no-override
defaults remain serial export generation and RAM preparation. Explicit serial,
RAM, comparison, empty and other strings retain their prior interpretation;
the private prefix does not consume a child's same-named argument. Historical
configurations describing old environment invocations remain as evidence.

Source `4e7b3f58bc` passes queued host control 979: four existing items in
2.37 seconds. Preparation and workload launch are mocked; lifecycle controls
use ordinary Python children, including owner death and inactivity. No
compiler, guest or image build runs. Relative to `0597100139`, three more
literal occurrences disappear: all tracked Python299→296, or237→234 outside
archive/history/proto. This is configuration validation, with zero new
definition proofs and unchanged measurement definitions.

### Shared case configuration and standalone fixture selections, November 19

The remaining production input/tool selectors now use the existing case
mapping: trusted-load inputs, native word-memory codegen and native value
encoding. Both trusted-load modes keep the same files and launch options.
The component binding's default library now points to the shared SDK product;
the installed guest-library override and explicit packaging API are retained.
Host980 passes one existing item in2.15 seconds, and host981 passes one in2.18
seconds. Tool invocation is mocked and stopped before compilation/execution.
Collection982 finds eight items in0.54 seconds, executing none.

Compiler helpers now consume this same mapping through pytest's shared
`--guest-config` (`--compiler-config` is an alias), lit's `compiler-config`
parameter, and the existing adapter's `--config` argument. Fifty inline
launches in49 specifications use `%compiler_case`; registered helpers,
required arguments, temporary-output handling and FileCheck expectations
remain unchanged. Host983 passes in1.13 seconds, with actual mapping reads,
mocked helper execution and lit substitution, including spaces in the config
path. Collection984 retains61 specifications in0.13 seconds.

Standalone context/state/AOT-export fixtures migrate six selector roles.
One input-selection helper replaces twelve identical derived-tool pairs;
the original build defaults and all compiled checks remain as before.
Their52 `os.environ` occurrences disappear. Setup plan985 completes with
no tests executed; collection987 finds19 standalone and two production
trusted-load entries in0.42 seconds, executing none. Standalone checks stay
outside the image pipeline. These observations establish import/collection
and configuration handling, not compiled-check correctness or guest execution.

The shared-config follow-up exposed an error in the newly added test:
986 retains one failure against a private pytest attribute and one passing
item. The public `getoption` correction is `dc42cb2bcb`;988 passes both
affected host items in2.71 seconds. All failed and passing raw outputs stay.

From `0597100139` to `dc42cb2bcb`, all tracked Python changes299→239
occurrences, or237→177 outside archive/history/proto. Eight removals are in
the production/test framework and52 in standalone fixtures; excluding the
standalone verifier as well gives183→175. The cumulative, consistently scoped
source reduction from `36986f4bbd` is229 occurrences. All14 historical L8/L8b
rows re-derived identically apart from the original raw-directory prefix.
There is no new definition proof, compiler/library/image build or guest run.

Remaining receipt journaling crosses marked tests, subprocess commands,
the tree runner and threaded guest launches. Removing its environment bridge
before each boundary has an explicit argument would lose child observations.
The installed component-library protocol and historical/frozen compiler
environment interfaces also remain; this batch does not claim their removal.

### Explicit recording context with legacy compatibility, November 19

The existing evaluation command now accepts a `--function-events FILE`
prefix. Command builders supply it only when explicitly requested; existing
commands keep their argument lists. One resolver selects explicit recording
context, then the active receipt, then the legacy environment bridge.
Workload launch config carries `function_events`, and parallel guest callbacks
and the live transaction's nested guest thread preserve that path. The
environment writer and historical command bridge remain functional.

The changing journal path belongs in workload launch config, keeping the
recorded command equal for resume. A new receiver alone must not replay a
completed workload. On `ad63d290ea`, queued host989 passes eight existing
items in2.91 seconds: legacy and explicit journals, context restoration,
parallel recording callbacks, actual workload-config handoff with guest
mocked, stable command equality, existing resume cases and ordinary-child
ownership. No actual guest, compiler or image runs. This is configuration
and receipt behavior, with zero new definition proofs.

Two duplicated reads merge into the shared resolver; the environment variable
itself is retained. Source occurrences become237 across all tracked Python,
or175 outside archive/history/proto. Relative to `36986f4bbd`,231 occurrences
have been removed or consolidated; this turn contributes62, including52 in
standalone fixtures. Tree-runner and saved-command boundaries remain the next
recording migration, with historical/frozen compiler and installed guest
protocols still retained.
Follow-up `473f9aed68` also preserves a receipt-only journal when measurement
creates its own observation state, independently of the legacy environment.
Control990 passes the affected existing host item in1.17 seconds. The other
recording/resume behavior is unchanged; no source-count or proof gain is
claimed for this follow-up.

### Tree-runner recording context, November 19

The existing pipeline and step scripts accept `--function-events FILE` after
their tree/output arguments, forwarding it as an explicit make value. Their
measurement recipes share the common evaluation entry, and `live-in-window`
uses that same command with an optional recording context. Selected targets,
workload resume commands, kernel/compiler inputs and measurement definitions
stay as before. The old writer remains while the saved-command edge migrates.

On source `7cdb5f61f9`, control991 passes three existing host items in11.55
seconds. A recording make fixture exercises both shell boundaries; a real
make dry run preserves a journal path with spaces, quotes and dollars.
The fixture symlinks committed test code, creating no source copy or generated
script. The live-window call is mocked and the existing receipt host control
passes. No compiler, library, image or guest is built or run; no source
occurrence reduction or new definition proof is claimed for this step.

### Saved commands and scoped receipt writers, November 19

The marked-test hook now scopes explicit recording context without changing
the process environment. Generated live descriptors declare their supported
CLI argument position. Historical arbitrary commands retain their original
argument list and receive compatibility environment only in that child;
their saved explicit environment selection still takes precedence. This
keeps installed inputs usable without extending the legacy setting to every
subprocess in the test.

Requested task arguments remain in `*-command.json`. If recording arguments
change the actual execution, `*-status.json` retains its exact `invocation`,
also printed in the stage log. A new receiver does not replay a successful
task, and its prior execution status stays intact. This is passive recording
metadata, with unchanged measured work and definitions.

On source `a27148bc6e`, control992 passes five existing host items in1.75
seconds. Real ordinary Python observers write records via both explicit
parameters and the legacy child environment, including a saved override.
Receiver-only resume changes avoid a child launch; the hook's context
restores and a presence-only child probe confirms that its inherited
environment stays unchanged. Existing live-result and resume controls pass.
There is no compiler/library/image build, guest run or new definition proof.

The hook's four `os.environ` occurrences become zero. A new test checks one
variable's presence without printing its value, adding one literal reference.
The net scopes therefore change237→234 across all tracked Python, or175→172
outside archive/history/proto. The compatibility interface remains at the
legacy child boundary; these are source-reference counts, not distinct
variables or verification gains.

### Final receipt controls and retired lease hint, November 19

The saved-command controls now live in a named test helper, and the tree
fixture uses explicit assertions. The grouped host check993 passes nine
existing items in11.98 seconds on `e47851efed`; test membership stays the same.
It covers the receipt hook, saved children and resume, tree/live-window
handoffs, workload comparison and ordinary Python-child ownership.

The canonical pipeline has held no tree lease since its removal and always
cleared `PIPELINE_LOCKED_TREE`. The downstream make conditional therefore
could not enable the tool's held-lock option through that runner. Source
`57243342db` removes the clearing/export and that dead conditional, preserving
the tool's explicitly supplied CLI option. Control994 passes the affected
host item in11.39 seconds, including its recording make and dry runs; no
guest is started. This removes one retired shell/make selector and changes
no Python occurrence count. CORE subsequently found that the option assertion
missed Make's removal of a leading recipe dash;994 alone did not establish
the option's absence. The corrected998 control below supersedes that claim.

The final source scopes remain234literal `os.environ` occurrences across all
tracked Python, or172outside archive/history/proto. Relative to this turn's
237/175, the net reduction is3: four hook operations removed and one
presence-only host probe added. Historical/frozen compiler and installed
guest interfaces retain their compatibility protocols. Both unchanged
extractors re-derived the five L8 and nine L8b published rows from retained
raw into `raw/environment-receipts-20261119`; all original fields agree apart
from the retained-directory prefix. No compiler/library/image build, guest
execution or new definition proof is claimed.

### Archive and native-tool configuration handoffs, November 19

The question is whether the remaining host archive/kernel-source selections
can use their existing arguments and shared recipe without changing compiled
code or measured work. Source `3a7bad31b2` removes the component loader's
environment fallback in favor of the existing `libbpf` recipe field. A missing
field keeps its existing configuration error, now naming that field. Control995
passes four host items in1.31seconds, checking exact recorded Clang arguments
with Clang intercepted, plus existing attribution/timeout and image-input
contracts. The archive remains a genuine input; no loader is built.

Source `959da59c25` retires the shared command's ambient `LLVM_BPF_SOURCE`
default. Its existing `--bpf-source` argument retains `auto` as default and
still feeds the same CMake input. The native-backend adapter already passes
the argument. Control996 passes three existing host items in1.31seconds;
the locator is intercepted before any configuration/build. CMake and the
compiler's implementation are unchanged.

Source `376d3a3233` passes the runtime description's `source_tree` as
`--kernel-source` to the native packager adapter, which now forwards explicit
options after its output path. Its default repository kernel and conventional
CXX/LLVM_CONFIG selections remain the same. The historical build-entry
script retains its separate interface. Control997 records one import failure
and one pass in11.46seconds: the fixture imported `componentizer` without the
`tools` namespace. No compiler ran before that failure. Source `e5ffec57a2`
repairs that import and the earlier lease-hint assertion. Control998 passes
four host items in11.73seconds. It executes the real driver/shell with the
committed recorder as its tool interpreter and intercepts the runtime caller
at packager dispatch. A positive `make -n` evaluates the retired conditional,
including Make's rewritten dash, so the corrected assertion detects it.

All controls run on will with four GiB limits and16host workers. No test node
is added, no guest starts, and no compiler/library/unit/image is built. The
kernel pin, compiler implementation, stored image/base, benchmark settings
and measurement definitions remain frozen; new definition proofs stay zero.
The final source counts are232literal Python `os.environ` occurrences, or170
outside archive/history/proto, compared with234/172 at this turn's start.
Three production references were removed and one explicit test setup added.
The unchanged extractors retain the prior14-row reproduction; it is historical
evidence and this configuration-only continuation does not rerun it.

### Encoder selection at the Kbuild child boundary, November 19

The question is whether callers can select the same encoder explicitly while
leaving Kbuild's wrapper protocol and all compiled products untouched.
`ee5f3fe7fd` adds `--pahole-binary` to the existing build command and migrates
the tree's Native/AOT recipes and retained-prefix link caller. The child
environment receives the explicit path; dependency tracking reads that same
environment rather than making a second process-environment query. Legacy
inherited selection and `scripts/pahole-globals.sh` remain supported. The
module-storage preparation now passes the encoder environment only to its
two Kbuild children, removing its process-wide mutation.

Control999 records one failure and two passes in11.83seconds. Its new fixture
stopped at the preliminary `olddefconfig` request, whose arguments intentionally
have no child environment, and consequently inspected the wrong command.
`f3818192a7` records that request without launching Make and stops at the
native command. Control1000 passes three existing host items in11.72seconds,
with a four GiB limit and16workers. The tests exercise actual CLI parsing,
explicit/inherited child inputs and dependency tracking, the retained-link
entry with subprocess execution intercepted, the module's retained-input
entry with controller/check intercepted, and `make -n` of the native recipe.
Temporary directories hold configuration/receipt fixtures only, with no
compiled product or copied source. No test node is added.

No kernel/compiler implementation, compiled unit/library/image, base,
benchmark setting or measurement definition changes. No build or guest runs;
new definition proofs remain zero. Source counts232→230all tracked Python
or170→168outside archive/history/proto comprise two removed producer
references, one consolidated query and one added host assertion. The wrapper
environment variable remains functional and is not claimed globally removed.
The prior14historical rows and unchanged extractors are retained without replay.

### Standalone effects-cache arguments, November 19

The question is whether explicit cache selection can reach every current
standalone consumer while preserving default inputs and comparison behavior.
`6f412fce2e` replaces the sole `EBPFOS_EFFECTS_CACHE` reader with an optional
`cache_root` argument. The comparison, scalar certificate, history/replay and
standalone runtime/batch interfaces forward it; their commands accept
`--cache-root`. The existing full effect-control program forwards the same
argument to its nested command calls. The default path and explicit-binary
bypass remain. The standalone plan command's duplicated `verifier.verifier`
namespace is repaired to its current package path.

Validation reuses that same control program with `--configuration-only` via
the local `verifier/Makefile` target. No new public test node, checker or
parallel implementation is added. Job1001 completes10configuration control
groups: selected construction path, omitted/explicit comparison cache,
explicit checker bypass, contract/scalar command arguments, scalar API
handoff, history/replay binding and the actual standalone plan/batch path.
Compiler, installation, comparison, source-reader and Lean execution are
intercepted. Mock `allowed` values in the raw CLI transcript are fixtures
and establish no source-effect or kernel proof. The result explicitly records
zero compiler/comparison/Lean/KVM runs. Temporary outputs contain configuration,
mock receipt and text fixtures, with no checker binary or copied source.

The queue request has a four GiB limit and uses the shared tree wrapper only
to invoke the verifier-local host target. Product targets gain no dependency
on the standalone checker. Both target forms were dry-run before submission.
All C++/LLVM/kernel implementations, compiled units/library/image/base,
benchmark settings and measurement definitions remain frozen; new definition
proofs remain zero. Source occurrences change230→229or168→167under the same
scopes, including standalone source. The prior14historical extraction rows
remain reproduced; unchanged extractors are not replayed here.

### Per-reader BTF tool selection, November 19

The retained per-CPU comparison used to prepend its captured-tool directory
to process `PATH` and restore it afterward. Concurrent readers could observe
that selection. Source `1017b41e95` passes the same composed search path to
the existing `btf_dump` reader instead. Omitted search-path arguments keep
ordinary lookup; explicit searches keep the captured prefix, empty/unset
inherited behavior and repository-kernel fallback. Split-BTF flags and the
ordering/comparison algorithm stay unchanged.

Control1002 passes one existing host item in11.66seconds with a four GiB
limit and16pytest workers. Its new helper exercises two concurrent readers
for unset, empty and populated inherited paths. bpftool execution is
intercepted; parsing stops before object comparison. Assertions check each
reader's explicit search, the parent's environment during and after the
intercepted call, default lookup, split-BTF arguments and fallback command.
No compiler, BTF tool, image/unit build, guest or new proof occurs. No public
test node is added. The full old/new compilation diagnostic is not invoked.

Two production environment references disappear and two host assertions
are added, so this batch's literal count delta is zero. Both its source parent
`053ea39591` and validated revision contain232all tracked Python occurrences
or170outside archive/history/proto. Concurrent `184421964d` adds three
environment-copy/PYTHONPATH references in the repaired regression controller
since the previous229/167snapshot. These ordinary child-environment inputs
are included in the current236/236baseline difference, with no attribution
to this BTF cleanup. The standard inherited PATH reader remains; a global
variable-removal or verified-definition gain is not claimed.

### Archive fallback local to a legacy build context, November 19

Hub and scoped-controller fallbacks used to select their image archive by
writing `EBPFOS_LIBBPF_ARCHIVE` into the process environment. Source
`080a1e1def` passes that same selected path to the existing build adapter.
Within the independently imported runner's existing context, its legacy
archive getter returns the selected path. Exit restores the getter together
with the context's original path attributes, including on an exception.
The default adapter behavior and existing explicit-missing-input rule remain.

This does not add a library argument to the shared CMake invocation. The
current builder's behavior is unchanged; the binding is for legacy builders
that already read their getter. External environment readers and the frozen
compiler/guest interfaces remain supported. No actual historical build or
source-capture helper is run to validate this argument handoff.

Control1003 passes two existing image-input host items in1.22seconds with
a four GiB limit and16workers. Its fake legacy builder reads the actual
context getter; a metadata-only file supplies the fallback's existing-file
condition. Assertions cover fallback selection without process mutation,
preserved explicit-missing failure, omitted/explicit arguments and exact
getter/path restoration after success and failure. No compiler, source copy,
library/unit/image build or guest occurs; new definition proofs stay zero.
No public test node is added. The two removed production references and two
added test setups leave source totals232/170unchanged, under the existing
scopes. This is removal of global writers, not of the legacy variable ABI.

### Explicit tool-build workers and one CMake build path, November 19

The question is whether the existing worker choice can be recorded as an
argument while preserving CMake's child protocol. `edc12fcb9d` exposes
`--jobs` and optional Python `jobs` across configure/lookup/install/build
interfaces. The existing tool-build caller passes the same count it formerly
placed in the environment. Configure and build children still receive that
value through `CMAKE_BUILD_PARALLEL_LEVEL`; omitted arguments retain the
inherited/default choice. No range restriction or benchmark setting changes.

`935846524d` reuses the captured child environment when composing PYTHONPATH,
keeping the repository prefix and inherited suffix. `b08867c56f` delegates the
single-target adapter to the existing group builder. It emits the same CMake
command, uses the same child environment and returns the same product path.

Controls1004/1005/1006 each pass the same existing host item in1.09/1.06/1.11
seconds after the corresponding source change, with four GiB limits and16
workers. The control exercises actual command parsing and API handoff, default
and explicit configure/build environments, single/group command shapes,
locator/install arguments and the caller's first-failure/PYTHONPATH behavior.
All CMake and install work is intercepted. Directory/lock operations and SDK
reads use mocks; no build folder, source copy or binary is created. The full
Ninja fixture remains unexecuted. This is configuration evidence, not a
compiler-output or kernel proof, and adds no public test node.

No compiler implementation, unit/library/image/base, benchmark setting or
measurement definition changes; no guest runs and new definition proofs stay
zero. Source occurrences232→231or170→169under the established scopes reflect
one consolidated query, not removal of standard environment protocols. The
prior historical rows remain reproduced without replaying unchanged extractors.

### Remaining protocol handoff, November 19

The recorded caller migrations are complete through `b08867c56f`. Their
remaining environment interfaces still have consumers. The table below
describes the observed boundaries; it is not a count of all live variables.
It adds no new command, test, admission decision or build requirement.

| Interface still consumed | Current source/consumer | Explicit caller interface already available | Retained boundary |
| --- | --- | --- | --- |
| Compiler type, Native and assembly inputs, including `EBPFOS_TYPE_BTF`, `EBPFOS_NATIVE_*`, `EBPFOS_ASM_FILES_*`, `P_X86_TABLE` | [run.environment and assembly orchestration](../../tools/eval/whole_image/run.py), C++ readers such as [debug_linkage.h](../../tools/componentizer/debug_linkage.h) and [compiler_imports.h](../../tools/componentizer/native_set/compiler_imports.h) | Existing image/Native options and prepared recipes supply these child inputs | Frozen compiler readers consume the current ABI. The virtual source/build-root translation also reads environment variables dynamically; a literal-variable scan alone does not establish dead code. |
| Relocatable kernel-link configuration, `AOTLINK_CONFIG` | [build.py](../../tools/aot/build.py) writes `link.json`; [ld.py](../../tools/aot/ld.py) reads it for the selected link | Existing build inputs/config/manifest arguments | Kbuild uses `LD` as a command and as an executable path in other rules. This handoff preserves the existing callback format and records no new link. |
| Encoder selection, `PAHOLE_BINARY` | Build child environment and [pahole-globals.sh](../../scripts/pahole-globals.sh) | `tools.aot.build --pahole-binary`, scoped module Kbuild environment | Known callers now pass their selection explicitly; the wrapper and inherited legacy selection remain supported. |
| Guest component library, `RT_COMPONENT_LIBRARY` | [component_version._library](../../runtime/link/component_version.py) and the existing guest launchers/package | Python `library` arguments; shared host-library default | Installed guest code still uses the environment protocol. The frozen guest package was not regenerated, and new guest-parser options were not introduced. |
| Function-event journal, `EBPFOS_FUNCTION_EVENTS` | [event_journal](../../tools/eval/function_table.py), saved-command child adapter in [measure.py](../../tools/eval/measure.py) | `--function-events`, copied launch JSON and scoped Python context | Arbitrary saved commands retain their child environment interface. Their requested command remains the resume key and exact executed arguments stay in status records. |
| Legacy archive input, `EBPFOS_LIBBPF_ARCHIVE` | Legacy getter/override handling and historical-controller child environment | Component recipe `libbpf`; adapter `library`; shared tool command's existing `--library` | Global fallback writers are removed. Getter binding serves legacy builders; the current tool-build caller's CMake archive configuration was not changed or proven by the fake-builder controls. |
| Standard process/tool settings, including `PATH`, `PYTHONPATH`, `TMPDIR`, `CMAKE_BUILD_PARALLEL_LEVEL` | External programs and child-environment copies | Per-reader search path, explicit tool `--jobs`/`jobs`, existing queue scratch inputs | The existing standard protocols remain. A copied environment is not by itself another project selector; values and benchmark settings stay unchanged. |

The last source observation remains468→231literal Python `os.environ`
occurrences, or406→169outside archive/history/proto, at the recorded source
revision. The maintainer's227distinct-variable/422-use baseline retains its
original attribution and unknown scan scope. Neither metric establishes that
231project selectors remain, nor that every retained C++/guest protocol has
been migrated. The per-batch records distinguish removed writers, consolidated
reads and added test expressions.

This handoff uses existing source and controls only. No tests, historical
extractors, compiler tools or guests were rerun. Raw evidence, the case5
write-up and all earlier results remain intact. Further duplicate-wrapper
consolidation can reuse these current interfaces while preserving their
clients and the existing kernel/compiler/image freeze.

### CSV byte-pagination consolidation, November 19

Question: can the two report pagination loops share one implementation while
preserving each report's publication behavior? Source `24ccb501ae` moves row
serialization and byte-based batching into `tools.common.csv_batches`.
`module_readiness.table_parts` keeps eager validation of all rows and a
900,000-byte row budget; `source_dependency_frontier.parts` keeps streaming
publication and its 990,000-byte budget with the existing header estimate.
Final file limits, page names, empty-input behavior and error handling stay
with their callers. No measurement definition or benchmark setting changes.

| Control | Setup | Result | Evidence |
| --- | --- | --- | --- |
| Existing measurement I/O item, queue 1007 | Source `24ccb501ae`; 16 pytest workers, 4 GiB limit; temporary data and mocked execution calls | 1 passed, 2.94 s | `/workspaces/store/trees/edit-loop-native/raw/steps-kops-csv-batching-host-20261119/kops-host-controls.log` |

The control covers quoted/Unicode row sizes, exact-limit boundaries, both
empty-input policies, oversized outputs and the distinct effects of a later
malformed row: the module report writes no page, while the dependency report
retains its completed first page. `make -n` selected only this host control.
There was no kernel/compiler/unit/library/image build or guest execution;
new definition-level proofs are zero. Historical raw and published result
rows were retained, and unchanged extractors were not rerun.

This removes two separate batching loops in favor of one shared loop. The
bounded production diff adds 24 lines and removes 21 (net +3); test support
adds 26 lines. It establishes shared behavior, not a source-size reduction
or completion of the whole-framework seventy-percent goal. No public test
node, new fixed check or admission rule was added.

### Retained report binary-JSON readers, November 19

Source `719bb42543` replaces eighteen copies of path read → gzip decode →
binary JSON decode across ten existing report modules with the existing
`tools.common.read_packed_json(..., binary=True)`. The callers are checkpoint
delta, full comparison, headline attribution, object closure, open-image
watcher, prefix refresh/report, regression-source retention, completed-clock
retention and terminal-authority count publication. Existing path bootstraps
precede the new imports in directly invoked reports. The authority module's
now-unused `json` import is removed.

Binary decoding keeps JSON's UTF-16 support and the original missing-file,
invalid-gzip and malformed-JSON errors. Selection, completion conditions,
exception adaptation and all report calculations remain with the callers.
Text-mode JSON, in-memory archive payloads and first-line command logs retain
their separate contracts. Measurement definitions and benchmark settings
are unchanged; the common reader itself was unchanged.

| Control | Setup | Result | Evidence |
| --- | --- | --- | --- |
| Existing measurement I/O item, queue 1008 | Source `719bb42543`; 16 workers, 4 GiB; temporary data and mocked execution | 1 passed, 2.89 s | `/workspaces/store/trees/edit-loop-native/raw/steps-kops-retained-json-reads-host-20261119/kops-host-controls.log` |

The existing item covers shared binary/text decoding errors and published
prefix row-count behavior. This is focused host evidence, not execution of
every report branch. No new helper API or test item was added. `make -n`
selected only that host item. Production changes are +28/-24 lines (net +4,
including imports); this is a bounded call-site consolidation, not a global
code-size reduction. Historical tables/raw remain intact; unchanged
extractors were not replayed. Kernel pin `7538567c23`, compiler and images
stay frozen; builds, new guest runs and new definition proofs are zero.

### Remaining observation CSV writers, November 19

`ed2d5818e3` replaces eight writer/header/row sequences in the L8/L8b,
TTY/sched-ext baseline, live tier, host contention, scheduler-kind and
record-storage reports with the existing `write_csv_stream`. Append-header
selection, field order, empty-row policy, stream ownership and error behavior
stay with callers. The live tier table explicitly keeps its original CRLF
ending; other tables keep LF. Production changes are +15/-27 lines (net -12),
with no new helper API or public test node. The experiment recipe adds 17
lines including its parallel/run-directory follow-ups, so combined source
is net +5, not a whole-repository reduction claim.

| Control | Source | Result | Raw under `/workspaces/store/trees/edit-loop-native/raw/` |
| --- | --- | --- | --- |
| Existing host I/O item, queue 1009 | `ed2d5818e3` | 1 passed, 2.95 s, 16 workers/4 GiB | `steps-kops-observation-csv-host-20261119/kops-host-controls.log` |
| Original L8/L8b data extraction, queue 1009 | `ed2d5818e3` | Both CSVs byte-equal to retained extracts; sequential execution | `retained-csv/`, `steps-kops-observation-csv-host-20261119/kops-retained-csv-controls.log` |
| Parallel/run-directory control, queue 1010 | `a08bfa6b8b` | Both CSVs byte-equal; two extractor commands overlap | `retained-csv-observation-csv-parallel-20261119/`, `steps-kops-observation-csv-parallel-20261119/kops-retained-csv-controls.log` |

The changed extractors rederive the same 5 L8 and 9 L8b historical rows from
the already-retained `environment-cleanup-20261119/ptview-l8/kvm-10` and
`ptview-l8-pcid/kvm-on-11` data. `cmp` checks entire files, including headers
and raw paths, against `environment-receipts-20261119`. No image or source
archive was extracted. The initial control used the default public raw
directory; its files remain. `72238510ee` adds the run suffix and parallel
make; a manual dry-run exposed missing recursive recipe loading, repaired
by `a08bfa6b8b` before queue 1010. Final dry-run selects extraction only.
The successful host item was not repeated after recipe-only changes.

These are historical-data and host controls, not new kernel execution or
performance measurements. Other report branches were not all exercised.
Measurement definitions, benchmark settings and frozen kernel/compiler/
image inputs stay unchanged. Guest runs, builds and new definition proofs
are zero; all original and intermediate raw remain.

### Retired environment instructions in helper diagnostics, November 19

Question: do missing-input messages still direct callers to removed
environment selectors? `b9209fed9a` corrects23messages across19files to name
the existing explicit Python arguments (`supplied`, `inputs`, `generator`,
`candidate`, `check` and the two baseline-image arguments). The function
signatures and skip conditions are unchanged. These helper entry points
are not newly connected to `--guest-config`; the messages now describe the
interfaces they actually accept. No compiler/guest ABI or default changes.

| Observation/control | Before | After | Evidence |
| --- | --- | --- | --- |
| Obsolete environment-setting instructions in the changed messages | 23 | 0 | Source `b9209fed9a`, 23 line replacements in19files |
| Live environment reads removed by this batch | 0 | 0 | Diagnostic strings only; recorded literal-query snapshot unchanged |
| Focused import/collection, queue1011 | Existing guest items | 34 collected,0executed,4.58s | `/workspaces/store/trees/edit-loop-native/raw/steps-kops-prepared-message-collection-20261119/kops-host-controls.log` |

The committed subset was dry-run first and queued with4GiB and the standard
16-worker pytest command using `--collect-only --guest`. This proves import
and collection, not execution of the helpers or their diagnostic branches.
No public test item, fixed source check or argument-routing API was added.
No compiler, library, unit, kernel or image was built and no guest ran;
new definition proofs remain0. Old raw and published rows remain unchanged.
The earlier CSV serialization cleanup now reuses the extractors' calculations
with changed serialization code; the JSON record distinguishes that from
the earlier unchanged-extractor replay rather than keeping a stale claim.

### Explicit component contract recipe, November 19

The next caller inspection found `EBPFOS_IMAGE_CONTRACTS` in the Python
packager's environment dictionary. This is a recipe-selection interface,
not a frozen C++ environment reader. `36c9a550fc` moves the existing path
selection to the `contracts` argument of `compile_trusted` and
`compile_components`, the source command's existing JSON configuration and
the image command's `--contracts` option. The old environment-dictionary
key is no longer interpreted; the runtime implementation documentation
records how to move its recipe path. Compiler child environments retain
their existing ABI. No compiler pass, verifier rule or runtime check is
added; the existing optional recipe steps and scope records are unchanged.

| Control/count | Before | After | Evidence |
| --- | --- | --- | --- |
| Production lookup of this Python selector | 1 | 0 | `runtime/link/image.py`, source `36c9a550fc` |
| Literal `os.environ` occurrences removed by this batch | 0 | 0 | Selector read the supplied dictionary, not process globals |
| Existing build-entry host item, queue1012 | Existing item | 1 passed,11.61s,16workers/4GiB | `/workspaces/store/trees/edit-loop-native/raw/steps-kops-component-contract-arguments-host-20261119/kops-host-controls.log` |

The control intercepts all compiler, codegen and scope-tool execution. It
checks default packaging while a stale selector is present, explicit
recipe expansion with a path containing a space, returned scope records,
the image CLI and the source config/component-worker handoffs. Synthetic
configuration pointers and logs are the only fixture files; they do not
contain executable compiler inputs or products. The existing test item
gains private assertions, with no new collected item. The job was dry-run
before submission; the passing subset needs no repeated full test.

No actual recipe compiler run, unit, library, kernel or image build occurs,
and no guest starts. These controls establish configuration forwarding,
not compiler output equivalence or a definition proof. New proofs remain0.
The earlier literal-query snapshot stays attributed to its source revision;
the new test intentionally contains the retired dictionary key and is not
counted as a live selector. Historical extracts and measurement definitions
are unchanged; unchanged extractors are not replayed. This batch does not
establish repository-wide migration or the global duplication-reduction goal.

### Current input documentation, November 19

The current testing and runtime-image guides still instructed users to set
retired selectors for task-entry modes, AOT container/canary inputs, generated
operations and source live replacement. The implementations already consume
argument lists from `--guest-config`. The guides now name those actual
options and use a single example JSON file for the two existing commands.
The former retired Workspace input paths in those examples become prepared
input placeholders. No test mode, work count, timing setting or source
implementation changes. Live compiler ABI documentation and the separate
legacy archive protocol remain; historical experiment records are untouched.

| Observation | Before | After |
| --- | --- | --- |
| Obsolete selector instructions in the two changed guides | 18 | 0 |
| Distinct retired names represented by those instructions | 13 | 0 |
| Runtime environment readers changed | 0 | 0 |
| New jobs, tests, builds, guest runs or definition proofs | 0 | 0 |

The option names and file-level keys were reviewed against `options` in
`test_kernel_rule_kvm`, `test_image_canary_kvm`, `test_generated_operations_kvm`
and `test_aot_live_kvm` at source `c97efb3231`. The shared reader accepts these
file keys; the live/generated-operation parsers also support node keys.
`git diff --check` passes. This is documentation review, not execution of
the example commands or a new test result; the results CSV gains no row.
Existing raw/measurements and the earlier source-query snapshot stay intact.

### Historical controller child environments, November 19

The remaining caller inspection found a process-wide `TMPDIR` write in
`regression_matrix.main`. `5121d25a16` scopes the same work temporary path
to the detached/supervising children and explicitly forwards it through the
recipe and census command adapters. Independent callers retain ordinary
inheritance when no temporary path is supplied. The existing worker's
scratch override, Python path prefix, archive bridge, logging and return
code handling remain. `main(argv=None)` also permits independent argument
lists without changing the command-line default or respawned arguments.
No new CLI option, resource limit or benchmark setting is introduced.

| Observation/control | Before | After | Evidence |
| --- | --- | --- | --- |
| Production process-wide TMPDIR write | 1 | 0 | Source `5121d25a16` |
| Controller literal `os.environ` occurrences | 4 | 1 | Copies/query composition share the child adapter |
| Private test-support literal occurrences | 0 | 6 | Controlled parent fixtures and assertions |
| Existing measurement I/O item, queue1013 | Existing item | 1 passed,3.11s,16workers/4GiB | `/workspaces/store/trees/edit-loop-native/raw/steps-kops-matrix-child-environments-host-20261119/kops-host-controls.log` |

The control checks unset/empty/set parent TMPDIR values, parallel detached
and supervising launches, interrupted launch preservation, inherited and
explicit recipe/census adapters and the existing worker logger's scratch,
archive, Python-path and source-run handling. Every child process and
scratch sample is intercepted; captured assertions use only known fixture
values. No environment dump or stored environment dictionary is added.

This establishes child-context handling, not a successful historical
compiler matrix. The existing historical source/archive/snapshot branches
and retired dependencies are not run or restored. No compiler/library/
unit/kernel/image build, guest, census or source snapshot occurs. The item
was dry-run before queue submission; no public item or fixed source gate
was added. The passing subset needs no broader repeat. Raw and published
extracts stay intact; unchanged extractors are not replayed.

The two changed Python files gain3literal occurrences in total despite
removing the global writer. TMPDIR remains a real standard child protocol;
this is not a claim of removing a project variable or meeting the global
duplication goal. Earlier whole-source counts keep their source attribution.
Measurement definitions and the compiler/image freeze are unchanged, with
zero new definition proofs.

### Remaining AOT report CSV writers, November 19

`1eb4af1b80` consolidates ten complete-table CSV writer sequences across
`boot_scope`, `compare_bodies`, `native_scope`, `export` and `census_export`
using the existing `write_csv_stream`. Field order, LF, extra-field policy,
empty-input behavior and direct-file failure effects stay with the callers.
The export collector still opens both gzip streams and writes both headers
before any rows, then writes each table's rows without another header.
Compression, publication and row/status selection are unchanged. The native
scope entry retains direct script use through the ordinary repository-root
bootstrap; its help also succeeds from `/var/tmp` with empty PYTHONPATH.

| Control | Source/setup | Result | Evidence under `/workspaces/store/trees/edit-loop-native/raw/` |
| --- | --- | --- | --- |
| Existing measurement I/O item, queue1014 | `1eb4af1b80`,16workers/4GiB | 1 passed,3.04s | `steps-kops-aot-report-csv-host-20261119/kops-host-controls.log` |
| Retained-row CSV replay, same job | Original job867 batch000, kernel `035a7de11875633b2ab5a865237db641808d599f` | 2016rows byte-equal to an independent original-dialect rendering | `report-csv-aot-report-csv-host-20261119/csv-control.json`; step log `steps-kops-aot-report-csv-host-20261119/kops-report-csv-controls.log` |

The replay reads only saved
`verified-batch-control-batch-000-20261116T221447Z/objects/verifications.json`.
The experiment's existing controls module exposes this metadata-only mode;
it reuses the production summarizer and compares every `entries.csv` byte
with the original DictWriter rendering of the same sorted records. The
explicit batch tag fills missing batch metadata; verdict fields are kept.
The output control receipt records zero new loads and compiler calls.
It neither inspects the current image nor creates a source/image snapshot.
The summarizer's ordinary scope text describes the historical input loads,
not a new load by this control. Original resource/uncertainty limitations
remain; the old batch is not promoted to a new complete census or proof.

Both targets were dry-run before submission. The host item covers existing
serializer contracts; the raw replay specifically checks census entries.
Other report/export branches were reviewed but not all executed. No new
pytest item or production admission check is added. Tests containing actual
C/BPF fixture compilation were not needed for this metadata check. Compiler,
unit, library, kernel and image builds, guest runs and new proofs are zero.
Measurement definitions/settings and all original raw remain unchanged.

The five production files change+21/-30lines (net -9). The independent
experiment control and make target add33lines, so combined source is net
+24. This is bounded production deduplication with explicit validation cost,
not achievement of the whole-framework seventy-percent reduction goal.
No environment interface is migrated by this batch; live frozen/standard
consumers found during the caller review remain supported.

### Runtime test command journals, November 19

`dcc3076207` replaces three local implementations of command capture,
journal append/write and failure handling with the existing `run_logged`
in the type-authority, field-range and owned-scalar test builders. Their
small `build` adapters still return None. Commands and compiler flags stay;
the journal keeps `argv`, `rc`, `stdout`, `stderr`, text capture, two-space
JSON indentation, no trailing newline and writing before CalledProcessError.
Unused JSON/subprocess imports are removed. The three Python files change
+9/-22lines (net -13); no helper API, test item or assertion is added.

Queue1015on `dcc3076207`, dry-run first, passes the existing measurement
I/O item in4.05seconds with16workers/4GiB. The three changed guest files
are also included for import/collection and deselected by the existing
host-mode selection; their compiler and guest paths are not executed.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-runtime-build-journals-host-20261119/kops-host-controls.log`.
This proves shared logger contracts and imports, not guest/compiler behavior.
No build, guest or new definition proof occurs; settings and raw stay.
No metric extractor changed, so unchanged historical extractors are not rerun.

## CMake and toolchain build-script cleanup, 2026-11-19

The question is whether the assigned build scripts can lose dead routes and
repeated recipes while retaining their commands before CORE's ordered builds.
The scoped baseline is193130b1c3. Before editing, all three 01-minimal dry
runs (`image`, `verified-census`, `live`,16workers) returned zero; their
3/47/72-line outputs are retained in the shared tree's
`raw/build-cleanup-cmake-20261119/before/`. The after outputs atfec0844735
are byte-for-byte equal, without normalized paths or reordered commands.

Commit60419e2f76 archives the unused335-line migration builder byte-for-byte
with README pointers. A tracked caller review found documentation/history
mentions but no current dispatcher, make or test invocation. Its old source
copies and comparison builds remain historical code, never executed here.
Commitfec0844735 shares the field-authority object-copy recipe and removes
an unconditional CMake wrapper. Both target names, order, paths, copy command
and dependencies stay. Owned live Python/CMake source lines1737→1399 across
seven→sixfiles;335lines stay archived and3lines are removed from the recipe.
There is one configure constructor and one build constructor before and after;
the retired standalone comparison module reduces module CLI entries2→1.
No claim of global70percent reduction follows from this bounded count.

| Check | Result | Scope |
|---|---|---|
| Three before/after make dry runs | zero return codes; bytes equal | Requested 01-minimal commands only |
| Queue1016 host item | 1passed,1.17s,16workers/4GiB | Existing argument control and real CMake script expansion |
| Archived diagnostic | bytes unchanged | Source preserved; no historical comparison executed |

Queue1016/trial1795104469407225402 runs the existing first-failure item on
fec0844735 after its dry run. The added31lines of support execute the actual
publication loop through `cmake -P`, with recording implementations of
add_custom_command/add_custom_target. Independent expected calls check both
commands, paths, dependencies and target order. Existing Python configure,
build, install and lock operations are intercepted; no compiler or guest runs.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-cmake-publication-host-20261119/kops-host-controls.log`.

This establishes recipe/argument compatibility, not compiled-image equality
or a boot. CMAKE_BUILD_PARALLEL_LEVEL still carries the explicit jobs choice
to nested pahole builds and configure-time builds; ccache settings also retain
their standard child protocol. The frozen C++ implementation, kernel, compiler
flags, measurement definitions and benchmark/resource defaults stay. No new
definition proof is produced. CORE retains the image-entry cleanup and ordered
builds; this completes the assigned CMake/toolchain cleanup slice. The earlier
2016-row CSV replay remains valid for its own unchanged serializer and is not
repeated for this unrelated recipe change. Counts and receipts are in
[cmake-cleanup-20261119.json](cmake-cleanup-20261119.json).

## CMake launcher cache recurrence, 2026-11-19

VERIFIED's November16 10:02 report identified a concrete build-script defect:
the restart dropped ccache but CMake retained `/usr/bin/ccache`, stopping every
build at its first C object until both launchers were cleared manually.
`configured()` passed launcher options only when ccache was present, so a later
configure with no ccache retained the old values. Source211002dd42 makes both
C/C++ launcher options unconditional, explicitly passing an empty value when
the binary is unavailable. Available-ccache behavior, compiler flags, worker
choices and all other configured inputs stay. There is no new gate/check.
The old immutable-source branch that skips configuration remains unchanged;
this repairs commands emitted for mutable configurations, not historical
snapshot execution. Current inspection found ccache absent and both shared
launcher cache entries already empty: no currently blocked build is claimed,
and no cache/configuration/product file was changed by this inspection.

The existing first-failure host item now covers absent/present/absent launcher
selection for both languages and inherited/explicit workers, with every actual
configure/build/install/lock operation intercepted. The extension adds5net
support lines, no public test item, no new production source line. Queue1017
on211002dd42 passes1item in1.20s with16workers/4GiB after its dry run; it also
retains the previously established CMake script expansion control. Receipt:
`/workspaces/store/queue/job-1017/trials/1795105424968835395/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-cmake-launcher-host-20261119/kops-host-controls.log`.
This proves command arguments, not a real compiler build or cache transition.
The earlier known failure is the reason for the fix; this host control does
not reproduce the original failed compilation.

Owned live source remains1399lines across6files (archive335lines retained).
The six measurement definitions, frozen kernel/C++ implementation and resource
settings stay. No compiler, unit, kernel, image or guest is run, and new
definition proofs remain zero. Existing green serializer/raw-row controls
are unrelated and not replayed. The linked
[lesson](../../docs/dev/lessons/cmake-cached-launcher.md) records the cached-option
behavior and its current configuration boundary without adding a new rule.
The three 01-minimal dry runs were repeated in parallel after this new source
change and compared against the original before files: every make and cmp
returned zero, byte-for-byte, without normalization. Those outputs stay in
`raw/build-cleanup-cmake-20261119/after-launcher/`. This confirms unchanged
outer make commands; the inner CMake launcher arguments change deliberately
as described above. It supplies no full CMake project or compiled-image proof.

## Focused census command consolidation, 2026-11-19

Four paths in the existing KOPS controls module independently built the same
verify-only census command: instruction cohorts, missing-literal bindings,
field classes and general refusal subsets. Sourceeed51c81e9 replaces the
repeated common arguments with one private `_verify_prepared` constructor in
that module. It still invokes the existing tools.aot.census_export command;
there is no second pipeline, CLI, selector, classifier or load check.
Each caller retains its complete option tail, including its original worker,
load-concurrency, memory, batch, CPU and timeout choices. File/pool selection,
preparation, comparison output, collection and classification stay untouched.
The field-class OOM explanation is retained with the two-load recipe.

The experiment source changes25added/40removedlines (net -15), including
comment reflow. No test or support source is added or modified. This is a
bounded reduction in four command constructors, not a whole-tree70percent
claim or a change to frozen census defaults. The shared CMake count remains
1399lines; this experiment file is outside that earlier scope.

| Check | Result | Limit |
|---|---|---|
| Queue1018 existing batch-recovery host item | 1passed,1.62s | Export processes and ELF inspection intercepted |
| Read-only old/new command expression review | Four callers equal at1and16workers | Argument construction only; no caller preparation or guest executed |

The host job runs the existing
`tools/aot/test_census.py::test_verify_only_census_reruns_only_the_batches_that_lost_their_guest`
on sourceeed51c81e9 after its dry run,16workers/4GiB. It checks durable batch
checkpoints after interruption, retrying only a failed batch, unchanged input
reuse and changed input reload, plus the actual instruction-cohort adapter,
collection-only mode, absent historical definitions and collected-cohort
joining. Synthetic object/engine bytes and recorded rows are test fixtures;
their verified labels are not current image results. All guest export Popen
calls and adapter subprocess calls are intercepted. No compiler is invoked.
The module's separate `qualify_type_names` helper does invoke compilers, but
belongs to another test and is not selected here. No full module/suite runs.

Receipt: `/workspaces/store/queue/job-1018/trials/1795105781518225632/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-focused-census-command-host-20261119/kops-host-controls.log`.
A separate read-only expression comparison against e0a921af42 evaluated the
four old command expressions and four new helper calls with recording run
functions and paths containing spaces. At1and16workers, complete argv and
kwargs pairs matched, including check=True; no subprocess was invoked by the
expressions. This is command review, not execution of the literal/field/refusal
preparation branches, and no permanent scanner or historical-recipe tool is
added. Their unchanged preparation/build branches remain unexecuted here.

The kernel/C++ implementation, image/base, all measurement definitions and
resource settings stay. Compiler calls, real guest runs and new definition
proofs are zero. Existing green CMake/serializer controls are unrelated and
not repeated. The source change is complete in its four-caller scope; CORE's
separate pipeline cleanup and ordered configuration builds remain with CORE.

## Retired baseline builders, 2026-11-19

The cleanup question is whether retired Python build and guest routes can
leave the active framework while keeping retained report calculations usable.
The current BASELINES registry already exposes only `summary`; calls, TTY,
sched_ext, replay and sched_ext_switch are absent. Tracked caller inspection
finds no current Python invocation of their build/guest handlers. Historical
replay configs still name three reporters, so those report functions stay
at their original module paths. Registry/source review corrects the earlier
impression that all these modules were active command handlers: it is their
reporter names that still matter, not a registered build command.

Source35058237c2 archives five originals byte-for-byte fromf2c0c00347 with
README pointers. Three short live modules retain the report functions without
changing their bodies. Dead image/module/compiler/guest launchers, their local
journal wrappers and obsolete child PATH/TMPDIR setup leave active code.
No live launcher is redirected, no runtime gate is added, and the current
summary command still exists with the same arguments. Historical source/root
assumptions remain in the archived originals; these are records, not relocated
runnable build commands. C/C++ controllers and fixtures, CMake target recipes,
experiment configs and all raw remain at their original paths.

| Scoped measure | Before | After |
|---|---:|---:|
| Five original Python wrappers / retained report modules | 5 | 3 |
| Their live source lines |509|127|
| Their literal os.environ occurrences |10|0|
| Registered baseline commands |1(summary)|1(summary)|
| New public test items |0|0|

All509original lines stay archived. The existing host item adds53support
lines (52private helper+1call), leaving329fewer live Python lines including
support. README/data records are excluded from source counts. No EBPFOS
selector is removed and no whole-tree70percent result is claimed. The earlier
CMake1399-line scope excludes these baseline modules and remains unchanged.

Queue1019/trial1795106385530675991 on35058237c2 passes the existing measurement
I/O item in3.20s with16workers/4GiB after its dry run. The added private helper
uses synthetic compressed call, TTY and sched_ext samples. It extracts only
the three original report function bodies from archived source into the live
report namespaces, invokes the original and retained functions in separate
fixture output directories and compares every file name and byte. Ten outputs
match: four call-report and three each TTY/sched_ext CSV/JSON/Markdown files.
Actual run/Popen calls are intercepted during comparison; archived module
top-level code and build/guest handlers are neither imported nor executed.
The fixture's image/source paths are record strings, not image files or source
trees. Sample values and generated prose are private test data, not measured
baseline results. Default production cycles/repeats/settings are unchanged.
The current `python3 -m tools.eval baseline summary --help` returns zero.

Receipt: `/workspaces/store/queue/job-1019/trials/1795106385530675991/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-retired-baseline-reporters-host-20261119/kops-host-controls.log`.
Original baseline measurement logs are absent on will, so this compatibility
control does not reproduce or recalculate published timing measurements from
original raw. The cleanup changes no report algorithm or measured row. The
source is complete in its five-wrapper scope; compiler/guest/image builds and
new definition proofs are zero. No frozen kernel/C++ implementation, benchmark
setting, six-number definition or CORE-owned pipeline changes. Counts and
limits: [baseline-wrapper-cleanup-20261119.json](baseline-wrapper-cleanup-20261119.json).
The three 01-minimal image/verified-census/live dry runs were repeated once
in parallel after this source change. All make and cmp return codes are zero;
outputs equal the original before files byte-for-byte, without normalization,
under `raw/build-cleanup-cmake-20261119/after-baseline-wrappers/`. These are
outer command expansions, not image builds or full-project configuration.

## Retired whole-image parser/watch entry, 2026-11-19

The existing whole_image.run module supplies compiler-stage and retained-result
APIs, so the module stays in place. Its old main parser/watch handler is absent
from CENSUS and has no tracked direct Python caller. The current matrix queries
run.stages; its compatibility launcher adds a main call only for registered
handlers. The similarly named runner.main in experiments/eval/test_run_wk.py
belongs to its separate run-wk.py orchestration module, not this module.
The report library's historical rerun text stays unchanged; no replacement
command or different benchmark settings are invented.

Source28cf8b1725 moves the original114-line entry body and its argparse import
to archive/tools/eval/whole_image/run_entry.py with archive/live README pointers.
The archive has118lines including context and is explicitly a historical
fragment requiring its original globals, not a relocated command. The body
bytes matchec9013eb6d. The live module1761→1644lines (-117including surrounding
blank lines); every remaining AST node matches the original after excluding
only main and the unused argparse import. No compiler-stage function, class,
module value, flag, environment protocol or algorithm changes. No test/support
source or public item is added. Source and coordination notice share this
commit after preserving both sides of an append conflict during rebase.

Queue1020/trial1795107045737359872 on28cf8b1725 passes the existing toolchain
first-failure host item in1.16s with16workers/4GiB, after its make dry-run.
It imports the retained compiler API and exercises build_all stopping at the
first mocked tool-build failure, together with existing configure/build/CLI
argument controls and the recording CMake script expansion. Actual configure,
build and installation are intercepted; no compiler runs.
Receipt: `/workspaces/store/queue/job-1020/trials/1795107045737359872/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-retired-whole-image-entry-host-20261119/kops-host-controls.log`.

Read-only recipe comparison additionally executes old/current stages across
eight combinations of granular mode and absent/present kernel/native selections:
all lists match. Only recipe data is constructed; no compiler or graph writer
is invoked. The initial plain package import lacked the existing flat
verifier_diagnostics search path; using the same whole_image path as conftest
resolves it without source changes. This is an import-context diagnostic,
not an observed product regression or a newly supported CLI route.

The outer 01-minimal image make-n output still matches the original before
bytes with zero make/cmp status, under
`raw/build-cleanup-cmake-20261119/after-whole-image-entry/image.log`.
Full census/live dry runs are not repeated here: units.mk explicitly names
run.py as a stages.mk prerequisite, and this source-only host check does not
regenerate the stage include. CORE's next normal build can revisit that
metadata edge. Eight recipe-list comparisons are not proof of a rebuilt
whole image or byte-equal generated graph. All CORE pipeline files remain
unchanged. Current kernel/C++ implementation, flags, resource settings and
six measurement definitions stay; compiler/guest/image/new proof counts zero.
The earlier unrelated green reporter/census controls are not replayed.
This completes the unused-entry scope and supplies no global70percent claim.
Data: [whole-image-entry-cleanup-20261119.json](whole-image-entry-cleanup-20261119.json).

## Retired census-supervisor entry, 2026-11-19

The existing open_image_watch module retains receipt/report helpers used by
checkpoint_delta, hint_triage, frontier and host I/O controls. Its main
supervisor entry is absent from CENSUS, has no direct __main__ guard and has
no tracked Python caller. Source2610a1c241 archives only that88-line entry
and its argparse import in a92-line historical fragment with README pointers.
The fragment requires its original globals and is not a relocated runnable
command. Entry bytes matchc6c6b4fe92. The live module309→219lines(-90including
import/spacing), with every other AST node unchanged. No test/support source,
public item, compiler/runtime check or new command is added.

The initial four-file scope overlapped changes arriving during the scope
notice's pull: USECASE9045be69c1 had already archived scope_class_compile and
scope_class_load and retained/adapted scope_terminal_authority;5fac13f739 fixes
its packed fixture. That reader now has a direct host test caller. The attempted
four-file edit stopped at the first absent builder before changing any file.
The scope correction is committed: KOPS leaves all three with USECASE's work
and changes only open_image_watch. Their source reductions are not KOPS gains.
The source push also retained both sides of a shared README append conflict.
No source or helper was restored from an older version.

Queue1021/trial1795107720261039520 passes the existing measurement I/O host
item on2610a1c241 in3.11s with16workers/4GiB after its dry run. It imports the
retained receipt library and checks its packed writer, together with existing
metadata controls using synthetic inputs and intercepted processes. The newly
retained terminal-reader fixture is part of upstream support, not new KOPS
test code; its collector/guest processes are intercepted too. The archived
supervisor is not executed. This is not runtime proof of every receipt helper.
Some helpers intentionally retain their current-source evidence capture, so
no claim that every possible helper output is byte-identical follows merely
from retaining their implementations.

Receipt: `/workspaces/store/queue/job-1021/trials/1795107720261039520/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-retired-census-supervisor-host-20261119/kops-host-controls.log`.
The outer01-minimal image make-n output matches the original before bytes,
make/cmp rc0, at `raw/build-cleanup-cmake-20261119/after-census-supervisor/image.log`.
The full census/live dry runs and generated stage include are not rerun here;
the prior run.py metadata-edge handoff remains with the normal build owner.

Compiler, supervisor/collector, guest/image builds and new definition proofs
are zero. Current measurement definitions, benchmark/resource settings,
frozen kernel/C++ implementation and CORE pipeline files stay. Previous
unrelated green tests are not independently repeated. The unused-entry cleanup
is complete in this one-module scope; no whole-tree70percent result is claimed.
Counts: [census-supervisor-entry-cleanup-20261119.json](census-supervisor-entry-cleanup-20261119.json).

## Verification-control CSV consolidation, 2026-11-19

Source d0c5b43333 replaces eight production CSV writer sequences in the existing
verification controls module with tools.common.write_csv_stream. Seven share
the same existing four-column comparison schema; the JIT-byte table retains
its dynamic row fields. The independent report_csv_controls byte oracle still
uses its original csv.DictWriter and is not redirected through the helper.
No CLI, production helper, test/support source or public test item is added.
The private comparison field constant records the existing column order.
Production delta is16added/26removed lines, net -10; this is no global70percent
claim or change to a measurement definition.

Rows, ordering, LF dialect, quoting, empty tables and default extra-field
errors stay. The instruction table still writes observed rows then missing
rows without another header. The literal-binding baseline writes its header
before evaluating comparison(baseline), preserving the header-only file if
that eager lookup raises; its per-cohort lookup still occurs before opening
the destination. No selection, class label, verifier verdict, counter,
preparation, compiler/guest command or resource setting changes.

Queue1022/trial1795108258691720514 runs the existing batch-recovery host item
on source d0c5b43333 after its make dry-run:1passed in1.61s,16workers/4GiB.
It covers synthetic checkpoint/retry and the actual instruction-cohort adapter,
including comparison/missing tables, collection-only paths, absent historical
definitions and joined saved cohorts. ELF inspection and export processes are
intercepted; no compiler, supervisor or guest runs. This does not execute the
literal/field/refusal/JIT preparation/load branches. The unchanged common
writer's broader controls are not independently replayed after this integration.
Receipt: `/workspaces/store/queue/job-1022/trials/1795108258691720514/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-verification-report-csv-host-20261119/kops-host-controls.log`.

A separate short metadata inspection reads the original1,770-row comparison
CSV from `raw/kops-definition-subset-register-class-1770-complete-a7-20261116/`
and renders its recorded rows through the existing common writer in memory.
The resulting bytes equal the saved file. The input is unchanged; no current
image, compiled object, load, new verdict or verifier count is inferred from
these historical rows. Evidence with exact input path/fields/row count and
zero new loads/compiler calls is retained in
`raw/steps-kops-verification-report-csv-host-20261119/retained-comparison-csv.json`.
This validates helper rendering of existing data, not all production branches.
No serializer output is published as a new census or count. Kernel/C++
implementation, all six definitions, benchmarks/resources and images stay.
Unrelated image/census/live and earlier green controls are not rerun; the
previous normal-build stage-graph handoff remains unchanged. The eight-site
cleanup is complete, within the committed verifier-experiment file split.

## Empty diagnostics in retained census comparisons, 2026-11-19

The existing census_compare tool accepts rows with an empty diagnostic during
normalization, but its changed-row display indexed splitlines()[-1] without
handling an empty list. A rejected→verified transition with diagnostic='' thus
printed aggregate counts and then aborted with IndexError partway through the
detail report. A short read-only host inspection reproduced this on the old
main with synthetic in-memory rows and a recording stdout; no census directory,
compiler or guest was used for that negative diagnostic.

Source1167d38617 displays a blank old/new tail when its raw diagnostic has no
line. Nonempty tails keep the same stripped last line and160-character limit;
required input keys, raw value string conversion, row order, diagnostic
normalization, buckets and all counters stay. No empty diagnostic acquires a
new status or verifier label. The commit explicitly records that measurement
definitions are unchanged. This is host report presentation, not a verifier,
compiler or runtime admission check and not a new proof. Production source is
net+1line; the existing batch-recovery test gains26lines, no public test node.
Combined Python net+27is a bug fix cost, not a cleanup size-reduction claim.

The regression case writes three paired synthetic raw-row records to the
existing test's temporary census directories and runs the real comparison
main. It covers empty new text, whitespace-only old text, both directions of
status changes, a same-status diagnostic change and long nonempty last lines.
It asserts completion, unchanged fixture totals/buckets and exact old/new
blank/nonempty detail text, including the160-character cap. Those fixture
verified labels are not measured kernel definitions. The module's separate
compiler helpers and real-guest paths are not selected.

Queue1023/trial1795108907182380860 on1167d38617 passes the existing
`tools/aot/test_census.py::test_verify_only_census_reruns_only_the_batches_that_lost_their_guest`
in1.62s with16workers/4GiB after the dry run. Its existing transport/adapter
processes and ELF inspection are intercepted, and the added comparison reads
JSON/prints text only. No compiler, image, supervisor or guest executes.
Receipt: `/workspaces/store/queue/job-1023/trials/1795108907182380860/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-census-empty-diagnostic-host-20261119/kops-host-controls.log`.
This is a host regression proof; it is not replay of a current/complete census.

Original inputs, frozen kernel/C++ implementation, benchmark/resource settings
and all six measurement definitions stay. No status classifier or normalization
pattern changed. New definition proofs are zero. No new CLI/helper/queue route
or permanent scanner is added. The earlier CSV serialization byte comparisons
and unrelated green checks are unchanged and not rerun. CORE retains normal
metadata/build integration and ordered configuration jobs; this completes the
one report-defect repair within the verifier-experiment scope.

## Diagnostic mechanism JSON totals, 2026-11-19

family_mechanisms groups retained diagnostic rows by mechanism, operation and
pointer class. Its CSV/Markdown report preserves those groups, but the JSON
summary used `{kind: count for group in rows}`: a mechanism appearing in
several operation/pointer groups kept only the last group's count. A short
host inspection reproduced definitions=2 but unknown-word total=1 from two
synthetic operation groups, with family input and file writes intercepted.
That diagnostic used no real census, compiler or guest and is not a measured
kernel count.

Source1b88e43a75 sums the already-computed grouped counts per mechanism for the
JSON summary. Overall definitions, input selection, instruction/state parser,
classification, examples, group order and CSV/Markdown values/layout stay.
Only the erroneous JSON per-mechanism values change; all six measurement
definitions remain unchanged, as the commit body records. No acceptance rule,
check, new status, CLI or production helper is added. Production net+2lines,
existing-test support+34, combinedPython+36; this is a correctness repair,
not a source-size reduction or global70percent claim.

The existing batch/census host item now also invokes the real family reader
against three synthetic diagnostic rows: unknown scalar in add and sub groups,
and a bounded scalar in another group. The regression asserts the corrected
mechanism JSON, sum(mechanism totals)=definitions, exact original CSV text and
retained Markdown group rows. It adds no public test item and exercises no
machine instruction or kernel behavior; its counts and examples are fixtures.
The instruction mnemonics/opcodes in this final fixture are consistent pairs;
there is no compiler or verifier rule being tested or changed by the grouping.

Queue1024/trial1795109513847851674 on1b88e43a75 passes the existing
`tools/aot/test_census.py::test_verify_only_census_reruns_only_the_batches_that_lost_their_guest`
in1.67s with16workers/4GiB after its dry run. Existing export/ELF operations
are intercepted; the added family case reads JSON and writes temporary
CSV/Markdown/text only. No compiler, image or guest executes.
Receipt: `/workspaces/store/queue/job-1024/trials/1795109513847851674/receipt.json`.
Raw: `/workspaces/store/trees/edit-loop-native/raw/steps-kops-family-summary-aggregation-host-20261119/kops-host-controls.log`.
This is a host regression, not an actual census replay or fresh verification.

The original retained data, frozen kernel/C++ implementation, benchmark/resource
settings and all measurement definitions stay. No real published diagnostic
counts are regenerated by this test. New definition proofs are zero. Earlier
serialization/byte-comparison/image controls are unrelated and not independently
replayed. The repair completes the JSON aggregation defect in the existing
verifier-experiment tool; CORE's metadata/build handoff remains separate.

## Census and live script slice, 2026-11-19

The 17:38 build-script assignment transfers the census/export slice to KOPS.
`8ffcef0ecb` puts the five repeated object/frame input selectors into the
existing preparation module. Census batch maps and live current batches keep
plan order; replay retains its set selection; subdivisions retain their
existing file-map order. The absent-frame `-` sentinel names no file.
`7f6215a1fe` moves the three-line capacity wait to
`archive/tools/aot/census-export-capacity-wait.fragment`, byte-for-byte.
The preceding zero-capacity branch already raises, so the loop cannot run.
The capacity calculation, error, worker bounds, batch identity/checkpoint and
resume rules, tier selection, commands and all six measurement definitions stay.

The four assigned scripts total 2,388 to 2,379 lines; the existing shared
prepare.py grows 109 to 118. The complete five-file scope stays 2,497 lines,
with one selector implementation and five callers instead of five copies.
Three source lines stay in archive, with a README pointer. No public test or
test-support source is added. This is duplication removal, not a global
70 percent reduction. The active census preparation CLI, export subprocess
worker and registered live measurement step stay; none is a dead target.
The scoped EBPFOS_TYPE_BTF setting still has frozen compiler consumers, so
it is retained for its existing opt child. Standard TMPDIR stays. The local
text writer has different newline/symlink behavior from the byte writer and
is retained rather than changing its contract. No tree.mk/tree.py edit is
needed for this slice; USECASE owns both files and the common build entry.

Queue 1025 / trial 1795110602512251482 passes two existing host items in 1.89 s
on `8ffcef0ecb`: census checkpoint/retry and live retained-plan rebind/receipts.
After archival, queue 1026 / trial 1795110718345418972 passes the existing
census item in 1.76 s on `7f6215a1fe`. Both use 16 workers / 4 GiB and were dry-run
first through the shared queue/pipeline. Export processes and ELF inspection
are intercepted in the census fixture; the live fixture uses metadata only.
These are host controls, not real guest, JIT or verifier execution. The
zero-capacity error remains by direct control-flow inspection; the selected
fixture exercises positive capacity and does not test that error branch.

The final 01-minimal image/verified-census/live make -n outputs all return 0
and compare byte-for-byte with the source-before baseline `b3cafd309b`, with
3/47/72 lines. Raw: `raw/build-cleanup-census-live-20261119/{before,after-final}`.
No build or guest executes. A metadata-only read of the historical
`kops-definition-subset-register-class-1770-complete-a7-20261116` plan
checks all 1,752 plan rows: the 3,504 input references and ordered file bindings
match the literal old selector. Compiled files and current images are not
opened, and no historical verdict or published measurement is recomputed.
The historical folder name is not a count of these plan rows or new proofs.

`census-live-cleanup-20261119.json` records counts, revisions and raw paths.
The scoped counts are handed to USECASE for engineering.md, keeping that
shared publication with one editor during the joint build-entry cleanup.
Kernel/compiler implementations, benchmark/default/resource settings and
original raw stay; new boots and new verified definitions are zero.

The follow-up at `7224081b87` replaces the remaining private checkpoint CSV
constructor with existing `write_csv_stream`, keeping fields, LF, ignored
extras, diagnostic exclusion and row sorting. Its StringIO remains private
until the existing atomic publication. Four live transaction receipt readers
reuse existing `read_packed_json(..., binary=True)`; both old expressions
and this helper pass decompressed bytes directly to json.loads. Text/UTF-8
coercion and exception wrapping are not introduced. No helper, CLI, test
source or public test item is added; production source decreases two lines,
taking the five-file scope to 2,495 (the four assigned scripts to 2,377).
The preceding 2,497-line counts remain the earlier archived-wait step.

Queue 1027 / trial 1795111162960065197 passes three existing host nodes in
1.84 s on the source reference, with 16 workers / 4 GiB after dry-run: census
checkpoint/retry, killed-piece healthy/answered handling and joined leaf
receipts. All fixture data are metadata, and census export processes/ELF
inspection are intercepted. The separate tier_check reader uses the same
direct binary substitution but is not called by these selected nodes. No
compiler, guest or real load executes. This is focused host evidence only.

For real retained-data confirmation, the 1,770 historical diagnostic rows
in `kops-definition-subset-register-class-1770-complete-a7-20261116/verification`
are rendered in memory using the literal old checkpoint code and the new
common call. Both are byte-identical, and the resulting 351,392 bytes also
match that retained entries.csv. This derives the CSV from diagnostic JSON,
not from a copy of the published CSV. Original raw, fields, verdicts and
image attribution remain unchanged. These 1,770 diagnostic rows differ from
the preceding step's 1,752 load-plan rows; neither is a new verified count.
Evidence: `raw/census-live-common-io-20261119/retained-checkpoint-csv.json`.
New boots/verified definitions remain zero, and all six definitions stay.

The same three 01-minimal make -n commands on this follow-up also return
zero and compare byte-for-byte to the original pre-cleanup baseline:
3/47/72 lines under `raw/build-cleanup-census-live-20261119/after-common-io`.
This is command equivalence; a compiler or image is not built. USECASE
continues as sole editor of engineering.md for the integrated scoped counts.

## Collector interruption repair, 2026-11-19

The assigned census runner had a separate cancellation race. Its finally
block took a snapshot of children, terminated and waited for them, and only
then cancelled queued futures. A worker released by that termination could
start another batch after the snapshot. The late child was outside the
cleanup list, and executor shutdown could then wait for it.

`651e99d25f` extends the existing checkpoint/retry node with a controlled
process substitute. Batch 000 finishes, batch 001 waits for termination,
and the collector is interrupted after the durable checkpoint. A controlled
wait lets the worker expose a late batch 002 before shutdown. Queue 1028 /
trial 1795111598716692127 fails in 1.68 s with the exact assertion
`queued batch started after collector interruption`. This is a reproduced
host scheduling defect; no real guest or orphan was created.

`b1adb52489` first cancels pending executor work, then sets a stopping flag
under the same lock that creates and registers export processes. Already
running preparation cannot create a child after that point. Existing children
are terminated/waited and the executor is joined. Normal loads and collected
verdicts keep their existing commands, settings and semantics. This stop
condition belongs to host orchestration during unwind; it adds no compiled
function eligibility, verifier, generated-code or kernel runtime check.

Queue 1029 / trial 1795111665378711737 passes the existing node in 3.70 s.
`1663a7b5b9` strengthens that same node with two cases: a pending future and
a future already preparing files before subprocess creation. The second
case needs the locked stopping flag; cancelling queued work alone cannot
stop a running future. Queue 1030 / trial 1795111782587805607 passes in
5.80 s, including the existing checkpoint retention and retry cases. All
three queued jobs used 16 host workers / 4 GiB, dry-run first. Process and
ELF substitutes stay in place. Signal-handler behavior, arbitrary host
signals and real guest termination are outside this control.

Production grows five lines and the existing test gains 49 support lines,
with zero new public test items. The five-file production scope is now
2,500, versus the preceding 2,495 and original 2,497. This is a correctness
repair, not a size-reduction claim. The previously published common-I/O
row/byte comparisons are unchanged and were not repeated. All six measurement
definitions and benchmark/guest settings stay. New boots/proofs are zero.

This turn also integrated USECASE's `763917ea86` shared make-entry change.
The three final 01-minimal make -n invocations on reference `1663a7b5b9`
return zero, but byte comparisons with the old pre-cleanup baseline differ:
image 3 to 70 lines, census 47 to 37, live 72 to 70. Census removes nested
make calls and directory messages; live removes the separate extract and
duplicate all invocation; image now expands the shared graph instead of
printing the old recorder/script entry. These are changed expansions, not
byte-equivalence passes. Logs and unified diffs remain in
`raw/build-cleanup-census-live-20261119/after-cancellation-fix`. KOPS did not
edit make/build/pipeline files. USECASE owns graph equivalence and integrated
engineering.md counts; its later `480a304f7b` entry change is not rerun here.
No image or compiler was built by these dry runs.

## 2026-11-21: changing the active Source set refreshes the make graph

Question: can the persistent build continue when extraction adds or retires
units while GNU make is reading its included stage graph? Filesystems job1894
used repository916cc0252c, kernelc6426300d8 and24 workers in the shared tree.
Native built and its guest feature capture completed; Source then failed on
retired `src/0_10360.bc`. The extraction index changed, but byte-identical
generic stage rules kept their old time and make kept the parsed old result
set. AOT linking and the boot comparison were not reached.

| Job | Source | Result | Time |
| --- | --- | --- | --- |
| 1894 | 916cc0252c | config0; boot2 at retired-source prerequisite | 11s +630s |
| 1895 | 27cb44ed65 | second expansion still collected a new unit before its result existed | 10.04s |
| 1896 | 314bdbf292 | existing extraction/retained-input control passed | 11.81s |

The final generator writes the current Source list into `stages.mk`; the
collection target derives its prerequisites from that list. A membership
change changes the included graph and causes make to reparse it. Equal
graphs and surviving unit results retain their timestamps. No output was
deleted and no compiler/verifier refusal or measurement definition changed.

The existing host control now runs the production graph generator and real
LLVM extraction for addition and retirement, with small substitute stage
products. It also retains its earlier incremental extraction/link controls;
no new public test item was added. This establishes the build-graph behavior,
not a new kernel/AOT execution or a completed filesystems image. Raw build and
both focused-test attempts remain at the paths in results.csv. The full
filesystems build continues in place as the execution confirmation.

## 2026-11-21: select the retained kernel after its restore marker

Question: can queued retained-image jobs leave the current kernel alone
until um760's restoration marker exists? The existing image-wait entry now
passes optional KERNEL_REVISION to the same marker reader. After the marker,
Git selects that revision in the sole kernel checkout; its actual revision
replaces the existing wait record's kernel field. The normal Git return code
propagates. The make timeout defaults to0 when omitted, matching the existing
Python reader's no-timeout behavior. No new eligibility or loader check exists.

| Job | Source | Result | Time |
| --- | --- | --- | --- |
| 1902 | d2530b32aa | existing marker/step-record control passes | 1.20s |

The existing host control verifies that an absent marker makes no checkout
or build call, and that a present marker invokes the requested checkout
before wait-only returns. Git mutation and build calls are intercepted;
this is no real kernel switch or KVM run.19 updated make-n previews also
pass:01 census skips verified-inputs and reaches only the existing exporter,
and04 readers retain their original commands behind the restored marker.
Actual restoration and guest outcomes remain pending their queued jobs.
