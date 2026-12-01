# Native input preparation

Question: can the measurement command retain each configuration's C inventory
and ELF denominator before AOT execution is ready, consume IMAGE's native
inputs without rebuilding its mechanism, and measure a completed startup
substep while the full-source rung remains open?

Setup: [config.json](config.json) uses the existing source-image builder with
one expanded build at `/workspaces/measure-inputs/build`. Configurations start
with tinyconfig and the retained BusyBox/AOT fragments, followed by cumulative
ladder fragments. The native source snapshot is
`/workspaces/aotinit-inputs/source`; it contains local changes and is not
reported as a clean kernel commit. The native build uses clang/LLD 18.
The existing source splitter writes inventory rows with C source paths for
definitions present in the supplied IR. Its empty unit-output selection
suppresses unused bitcode files, without selecting which inventory rows appear.
LLVM dwarfdump and the measurement command identify C definitions in each
configured native ELF independently of that source capture.

[supplied-inputs.json](supplied-inputs.json) instead reads IMAGE's native ELF,
kernel configuration and linked IR directly from
`/workspaces/rung1-inputs/01-minimal`. It stores measurement metadata under
`/workspaces/measure-inputs/supplied-rungs/01-minimal` and never enters Kbuild.
IMAGE records source base `ea90a38f04a0c4ba64b53e93e6501d4cf06a4474` with local
changes. The actual guest identifies Linux 7.1.8, clang/LLD 18.1.3, built
October 30 at 06:26:27 UTC. A real KVM guest uses four CPUs, 2 GiB RAM, BusyBox,
virtio console and a read-only virtio block input. Its stdout and stderr are
compared with IMAGE's retained native control.
IMAGE later supplied `source-modules.json`, containing the full-LTO module and
the captured, objcopy-namespaced non-LTO startup C inputs. The measurement
preparation now reads every module named by that producer manifest with the
same existing source splitter. The definition reader joins their tables to
the supplied native ELF; module-local inventory IDs do not merge distinct
native functions. No native build, source capture or compilation is added to
this intake.

The native ELF was replaced at its existing path. Supplied-image preparation
therefore reads fresh inventory and DWARF metadata rather than reusing its
previous successful preparation. An explicit fresh metadata read preserves
earlier raw output and exit receipts. The matching measurement recipe names
all tables returned by this preparation.

The next supplied minimal image was built on October 30 at 09:22:53 UTC and
handed over at 09:23. Its actual guest reports Linux 7.1.8, clang/LLD 18.1.3,
build #5. The same inventory-only command refreshed all source-module tables
and its native ELF denominator without building a kernel. Current input
metadata is under `results/measure-supplied-minimal-0923-20261030/`, with the
previous intake preserved there.

This minimal configuration omits `CONFIG_PROC_PAGE_MONITOR`. The first KVM
control reached the shared RAM exporter, which requires `/proc/self/pagemap`;
serial output records `RAM export open: No such file or directory`, followed
by a host result-frame parsing failure. No output equality verdict is claimed
for that attempt. The separate retry uses the shared runner's existing serial
channel and returns a complete archive; BusyBox and virtio stdout and stderr
match the retained native baseline. Both attempts remain raw under
`results/measure-minimal-0923-native-kvm-20261030/` and
`results/measure-minimal-0923-serial-kvm-20261030/`.

The measurement recipe now selects that existing channel with
`boot.export_transport`. The existing step runner forwards its environment
to the shared boot process; the parent environment remains unchanged. A
focused test executes a real child process to check the selected value, and
the command integration test checks the recipe forwarding. The shared guest
runner, kernel configuration and measured mechanisms are unchanged.
The completed full-configuration native image also boots in KVM with the same
BusyBox, devices and read-only block input. Its workload stdout and stderr
match the supplied minimal native baseline. Actual kernel version, launch
command and output remain under `results/measure-full-native-kvm-20261030/`.

| Check or input | Result |
|---|---|
| Minimal native ELF definition inventory and denominator | Ready |
| Network native ELF definition inventory and denominator | Ready |
| Filesystem native ELF definition inventory and denominator | Ready |
| Isolation native ELF definition inventory and denominator | Ready |
| BPF native ELF definition inventory and denominator | Ready |
| Full-configuration native ELF definition inventory and denominator | Ready |
| Original-source IR from those native preparations | Incomplete: source inventory tables have headers only; handed to IMAGE |
| Supplied IMAGE minimal inventory and native ELF denominator | Ready, using its own ELF |
| Updated supplied modules, including non-LTO startup C | Ready, consuming every module in the producer manifest |
| Updated native image after the module handoff | BusyBox and virtio stdout/stderr pass in KVM |
| 09:23 minimal native image inventory and denominator | Refreshed |
| 09:23 image through default RAM export | Failed: required pagemap interface unavailable; no output equality verdict |
| 09:23 image through existing serial export | BusyBox and virtio stdout/stderr pass in KVM |
| Recipe channel selection and child environment | Pass in focused unit controls |
| First startup-class paired AOT attempt | Native completes; AOT has no guest completion after BIOS output |
| Completed PIC startup-class paired native/AOT attempt | Both boot; BusyBox and virtio stdout/stderr match in real KVM |
| Completed-substep scheduling with parent rung open | Focused regression passes; unchanged declaration does not repeat the attempt |
| New matching native24 source-module intake and own ELF denominator | Ready, in a separate retained input directory |
| Matching native24 BusyBox and virtio KVM control | Pass: stdout/stderr match the retained native baseline |
| Supplied native BusyBox and virtio KVM comparison | Pass |
| Completed full-configuration native BusyBox and virtio KVM comparison | Pass |
| Focused input, resume and command/CLI unit controls | Pass |
| Six summary metrics with native causes retained per definition | Pass in unit control |
| Retained v9 native/AOT comparison through shared image-workloads CLI, followed by final-ELF tier reader | Pass |
| Full make test | Maintainer owns central validation; workstream job cancelled under the new operator policy |
| Focused measurement/CLI controls after environment recovery | Pass |

[runs.csv](runs.csv) retains verdicts, timings and raw output locations.
Native preparation records and definition tables remain beside their input
ELFs. Raw supplied-native execution is in
`results/measure-supplied-native-kvm-20261030/`; source-reader refresh output
is in `results/measure-development/source-inventory-refresh.log` and
`results/measure-development/source-inventory-final-refresh.log`. The final
refresh reuses completed native stages and replaces only the full-rung
inventory reader; it starts no native rebuild.
The full test failure is retained in
`results/measure-development/make-test-current.log`: the shared tool called
`nativeEntryLandingPadBytes` without its current declaration during setup.
Its subsequent retry was interrupted without an exit receipt when the
Workspace restarted after the maintainer-reported storage fault at 07:38 UTC.
The old processes are absent; that run supplies no completion verdict.
Its original output remains under
`results/measure-development/make-test-inputs-retry*`, with the interruption
record in `results/measure-development/workspace-restart-20261030.json`.

The first recovery test stopped immediately because the restarted Python
environment lacked pytest. Installing the declared `requirements-test.txt`
restores pytest and lit in the Python environment used by Make. The focused
measurement/CLI controls then pass. A fresh full run used the existing
Makefile lock and wrote `results/measure-development/make-test-post-restart-ready*`;
that supervisor subsequently disappeared without a final receipt. Workspace
PID 1 reports a later start at 08:26:36 UTC. Its interruption record is
`results/measure-development/make-test-post-restart-ready-interruption.json`.
The user-installed pytest package was absent again, so test dependencies now
live in the reusable environment `/workspaces/measure-inputs/test-python`,
installed from the same declared requirements. Focused module-intake controls
pass there. This changes test setup only.

The operator then assigned full-suite runs to the maintainer. MEASURE's
remaining queued full-test process group was cancelled, with the retirement
record in `results/measure-development/make-test-module-intake-retirement.json`.
The changed reader passes focused unit tests and a real KVM control using the
updated supplied native image. Its current kernel identity, launch and output
are retained in `results/measure-startup-native-kvm-20261030/`; inventory reader
commands and metadata are in `results/measure-supplied-startup-inputs-20261030/`.
Earlier intake tables are retained there under `previous-intake/`.
No interrupted job is called a compiler or verifier rejection.

The input reader now accepts supplied native configuration and ELF paths.
Changing the requested inventory path refreshes that rung's metadata. A
resumed stage reuses only its recorded command; an observed change from the
batch inventory to the C-source inventory reruns the requested reader and
preserves the earlier output and exit receipt. Interrupted output is retained
as well. Boot comparison uses the shared `tools.eval image-workloads` command,
following the removal of the old boot-module entry point. Measurement still
reads placement from the final ELF itself.

The summary previously added native-cause subtotals beyond the specified six
metrics. It now reports exactly the six metrics from `docs/measurement.md`;
causes remain on the per-definition rows. This corrects the report without
changing a denominator, tier, cause classification or compiler decision.

The plain `python3 -m tools.eval measure` command now selects this ladder,
instead of the superseded broad-image build recipe. Explicit `--config`
still consumes a supplied image recipe. The default-command regression uses
one pending rung and one supplied rung and confirms that the supplied rung
uses its own ELF and report directory. Missing measurement recipes print
`awaiting_inputs`, with no compiler, guest or coverage claim for those rungs.
The supplied minimal startup-class recipe is now attached and has produced
a failed first attempt and a passing PIC startup-class attempt.

Limits: all native builds and ELF inventories finished, but their retained
`linked-ir.bc` modules supply no C-body rows to the source inventory reader.
The native ELF denominators come from concrete C DWARF records. The earlier
claim that these preparations also supplied complete original-source
inventories was incorrect. Raw decoded modules and the observed empty-source
condition are retained in `results/measure-native-source-scope-20261030/` and
handed to IMAGE. This is a source-capture problem, not a compiler or verifier
rejection. No source-restoration or compiler coverage claim follows from these
inputs. IMAGE's separately supplied minimal IR does contain C source bodies
and remains usable. Its later producer manifest also includes the non-LTO
startup C inputs, which are now included by the measurement reader. Compiler
coverage still requires actual per-function compiler receipts.

The shared boot base already enables BPF, so the isolation and BPF
preparations currently resolve to identical configurations. These preparations
are not reported as distinct completed measurements. IMAGE's supplied minimal
configuration also differs from the preparation configuration; its own native
ELF supplies its denominator. Non-LTO C startup code remains in that ELF
denominator; consuming its supplied source inventory does not establish a
compiler result. Missing compiler receipts remain unknown. The supplied
first startup-class AOT image did not complete its guest boot. The PIC repair
now passes the paired workloads, but no full source compiler receipt set has
been supplied for the minimal rung. The native-only
control establishes no AOT execution, verifier admission,
live replacement or coverage. The retained v9 pair is a command control, not a
current ladder result. Full-suite success is not claimed by this workstream.

The first startup-class AOT image arrived at 09:50 and was measured with the
same default command, using its actual startup compiler receipts and every
supplied source-module inventory. The native arm completed BusyBox and virtio.
The AOT arm returned only BIOS boot text and no guest-completion marker. The
[first AOT attempt](../rungs/01-minimal/2026-10-30/analysis.md) publishes the
six-field result and per-definition rows. Unavailable totals remain unknown;
this is an early-boot cause for IMAGE and supplies no running-image coverage.
Full source compilation and a completed all-source rung are still pending.

IMAGE then completed its startup PIC repair in commit `3022ea4260`, with
[focused tests and paired KVM evidence](../../aot/a3d/rung1/startup-source/analysis.md).
The first invocation after that completion skipped the new input because
measurement only recognized top-level Done rows, while A3d remained open.
The existing command now includes a recipe's `completed_milestones` alongside
those rows. This supplies the existing completion cadence with the actual
finished substep; it does not require the unfinished parent to be marked done.
The regression retains the failed receipt and permits one new attempt, then
skips unchanged completion declarations.

The [second startup attempt](../rungs/01-minimal/2026-10-30-02/analysis.md)
uses all supplied source-module inventories and actual startup-class compiler
receipts. Separate real KVM guests boot the native and AOT images; BusyBox and
virtio stdout and stderr match. The native guest identifies Linux 7.1.8,
clang/LLD 18.1.3, build #8 at 10:09:27 UTC; AOT identifies the same tool versions,
build #10 at 10:25:44 UTC. Each uses four CPUs, 2 GiB RAM, the retained BusyBox
and virtio inputs, and serial result export. The unchanged modified source
snapshot has the producer-recorded base above; no clean source identity is
asserted. Commands, kernel identities, image hashes, serial output and result
archives remain under `results/measure-startup-pic-aot-20261030/01-minimal/`.
The command's six metrics and per-definition rows describe this startup-class
image. The running startup bodies are trusted; this supplies no verifier
safety claim. The compiled total and live-replaceable total remain unknown.
Native placement is not a compiler-rejection total: other source modules have
not supplied their complete compiler results. The failed first attempt stays
unchanged and is not a numerical baseline for a causal compiler gain.

IMAGE subsequently replaced its preparation route after observing source/guest
name drift. Its new matching input set is
`/workspaces/rung1-inputs/01-minimal-matched`. The existing
[supplied-inputs.json](supplied-inputs.json) intake now reads every module in
that set's manifest and its own native ELF, without a native build. Metadata
is retained separately under
`/workspaces/measure-inputs/supplied-matched-rungs/01-minimal`; the earlier
input tables and both published image attempts remain intact. This intake
uses the same reader, rather than reusing the older source set's denominator.

The real native control identifies Linux 7.1.8, clang/LLD 18.1.3, build #24
at 18:34:45 UTC. Four KVM CPUs and 2 GiB RAM run the retained BusyBox/virtio
workloads, with serial result export. Workload stdout and stderr match the
retained native baseline. Raw command, kernel identity, serial output and
comparison are in `results/measure-matched-native-kvm-20261030/`; metadata
reader output is in `results/measure-supplied-minimal-matched-20261030/`.
Focused measurement/CLI controls pass. This completes the new native intake
milestone only. It supplies no AOT, verifier or live-replacement result. The
older full-source compiler receipt belongs to the earlier source set and is
not combined with these newly matched native inputs. IMAGE is preparing a
new full-source compilation and matching image; the default measurement
recipe continues to describe the separately published startup attempt until
that handoff is ready. No clean kernel/source identity is asserted.

The operator subsequently authorized publication at completed stages, the
runtime transaction path beside AOT, and compilation/verification across the
whole ladder before its ordered boot comparisons. The same measurement module
now writes each completed stage through its existing report writer. Build
admission is reported independently of workload boot; a verifier rejection
followed by trusted admission stays trusted. A later runtime or AOT failure
cannot erase the compilation/verification snapshot. Missing original-source
or admission records remain unknown.

The existing `image-workloads` runtime transaction consumes every supplied
matching startup object, on native24. It reaches the upstream verifier, which
rejects the native sequence for the verified tier, and retries trusted. The
transaction then returns `EOPNOTSUPP` during linking, before its workload. This
supplies no runtime running total and is not a compiler/JIT native verdict.
The actual failure and owner stderr are retained under
`results/measure-staged-runtime-matched-20261030/runtime/`. LIVEAOT owns the
replacement mechanisms and the counting-record contract; no live capability
is inferred from a successful load or a target catalogue.

Separate AOT boots of native24 and startup AOT25 match BusyBox and virtio
stdout and stderr. Actual Linux7.1.8 clang/LLD18.1.3 identities, serial logs,
launch commands, image hashes, result archives and comparisons are retained
under `results/measure-staged-runtime-matched-20261030/boot/`. Native24 was
built18:34:45UTC, AOT25 at19:02:53UTC; each guest uses four CPUs and2GiB RAM.
The [matching report](../../../archive/experiments/measure/rungs/01-minimal-matched/2026-10-30/analysis.md) and
its compilation, verification and runtime snapshots publish the six fields
and per-definition rows for each path. Its AOT result passes, runtime result
fails, and the command returns failure overall. Compiler/verifier totals for
the unattempted full source remain unknown. The new denominator belongs to
native24/AOT25, and is not used to claim a causal delta against source8.

All completed original native preparation denominators also have stage
reports, produced by `measure --ladder prepared-stages.json`, under each rung.
Those original source inventories were incomplete; these reports publish
only the available definition stage. Isolation and BPF still share a resolved
configuration and are not distinct completed ladder configurations. The
current main ladder recipe starts fresh native captures through the existing
shared builder, retains a separate expanded build for each rung, compiles all
manifest modules with IMAGE's committed compiler tools, and invokes shared
packaging, pools/binding and upstream KVM export. No compiler, verifier, JIT,
entry-replacement or image mechanism is developed here. The new source capture
is needed because the old modules cannot supply actual C bodies. Compiler
inputs needed for later packaging remain durable workspace inputs. The
initial preparation orchestration was interrupted to integrate the complete
stage recipe; partial Kbuild objects and raw logs remain for ordinary reuse,
without an assigned compiler, verifier or execution verdict.

| Stage/runtime update check | Result |
|---|---|
| Completed original native definition stages across the ladder | Published by the same command, with unavailable later stages unknown |
| Compilation and build-admission snapshots before boot | Retained with per-definition rows |
| Matching native24/startup AOT25 BusyBox and virtio | Real paired KVM stdout/stderr parity passes |
| Same startup bodies through the runtime transaction | Actual upstream load/retry then unsupported publication; running unknown |
| Runtime failure beside a passing AOT path | Both outcomes retained; command reports overall failure |
| Every module compiled and later rungs continue after a verifier-stage failure | Focused regression passes |
| Full-source ladder compilation and upstream verification | Active preparation; no completion claim |
| Live-replaceable | Unknown, awaiting LIVEAOT's completed record contract |

The fresh network capture has also completed its
[definition stage](../rungs/02-network/build-stages/analysis.md), including
every supplied full-LTO and non-LTO startup module. Its separate build and
native ELF remain under `/workspaces/measure-inputs/builds/02-network` and
`/workspaces/measure-inputs/staged-rungs/02-network`. The existing command
published the denominator and per-definition rows immediately; later fields
remain unknown. Native build time was1022.1433822577819seconds, and the report's
ELF reader took3.7838108679279685seconds. This stage has no new guest execution
claim. Raw build, inventory and reader results are retained under
`results/measure-staged-ladder-20261030/`. The worker has moved to the filesystem
rung's native capture before the all-rung compilation and verification pass.

The [fresh filesystem definition stage](../rungs/03-filesystems/build-stages/analysis.md)
is now complete as well. Its native build took1098.1633853418753seconds and
the measurement ELF reader took4.143717447295785seconds. The command retained
all source module tables and published the denominator and per-definition
rows; the remaining fields stay unknown. This is a host definition stage,
with no new guest execution claim. Its raw evidence remains in the same
ladder run, and isolation native capture is active in its separate build.

Staged publication now bypasses the historical once-daily gate: a completed
stage does not need a new top-level schedule token. The regression preserves
the preceding failed report while allowing the next stage report; all44
focused measurement/CLI controls pass in0.91seconds. The same command produced
the [next matching startup report](../../../archive/experiments/measure/rungs/01-minimal-matched/2026-10-30-02/analysis.md)
without changing the completion tokens. Real KVM native24/startup AOT26
BusyBox/virtio stdout and stderr parity passes. The runtime transaction still
returns `EOPNOTSUPP`, so the overall command exits1 and runtime running remains
unknown. The retained raw commands, images, archives and comparisons are under
`results/measure-staged-cadence-kvm-20261030/`; total command stage time is
19.571141751483083seconds. This remains the startup class, with full-source
compilation/verification preparation active separately and live counting
awaiting LIVEAOT. Older report configs and outcomes are unchanged.

The [fresh isolation definition stage](../rungs/04-isolation/build-stages/analysis.md)
is complete. Native build time was1140.4394320696592seconds and its ELF reader
took4.216413174755871seconds. The existing command published the denominator
and per-definition rows, with later fields unknown. This remains a host
definition stage with no new guest execution claim. BPF capture now runs in
its own build directory. The original isolation/BPF resolved configurations
are identical; this does not establish distinct completed configurations.

The [fresh BPF recipe definition stage](../../../archive/experiments/measure/rungs/05-bpf/build-stages/analysis.md)
has also completed. Native build time was1097.598743095994seconds; its ELF
reader took4.578617475926876seconds. The command retained every supplied
source-module table, the native ELF denominator and per-definition rows.
Later fields remain unknown, and no new guest execution is claimed. This
recipe uses the same resolved configuration as isolation, so it supplies no
claim of a distinct completed configuration. The full native capture is now
active in the final rung's separate build directory.

The [fresh full-configuration definition stage](../../../archive/experiments/measure/rungs/06-full/build-stages/analysis.md)
has completed the native/source preparation pass. Its native build took
907.163383807987seconds, and its ELF reader took3.129681196063757seconds.
The command published this configuration's denominator and per-definition
rows; later fields remain unknown. This is a host definition stage, with no
new guest execution claim. Every rung now has its own retained native/source
inputs and expanded build. The same controller has entered all-module
compilation at the minimal rung using IMAGE's committed compiler tools;
upstream verification and ordered boot comparisons remain unfinished.

The same controller completed the [fresh minimal compilation stage](../rungs/01-minimal/build-stages/analysis.md)
on October 31 at 02:20 UTC and published it automatically. All source modules
from this fresh matrix capture were passed to the immutable `compiler-matched`
tools, including the full-LTO module and non-LTO startup C modules. Source
compilation took 18881.013022518717 seconds; the native ELF reader took
2.613345704972744 seconds. The six fields emitted by the command are:

| Measure | Definitions |
| --- | ---: |
| Definitions | 22743 |
| Compiled | 22743 |
| Running as eBPF from boot | unknown |
| Verified | unknown |
| Live-replaceable | unknown |
| Native | unknown |

Per-definition rows and the compilation snapshot are retained beside the
prior definition snapshot. Raw compiler and stage receipts remain in
`results/measure-staged-ladder-20261030/`; the measurement reader output is
`01-minimal-measurement/` within that directory. The existing controller has
moved into packaging. No second measurement, compiler, packaging or verifier
pipeline was started for this publication. This host compilation result makes
no upstream-admission or guest execution claim. It is separate from native24,
new native32, network35 and focused startup-control results; no earlier stage
receipt is transferred between these cohorts.

IMAGE corrected the shared ladder exporter path in88baf26254 to the actual
`exporter/image_export` executable. The current controller read its recipe
before that commit and keeps its original argument; the next normal command
invocation will consume the corrected recipe and reuse completed stages.
No worker was stopped or duplicated. On October 31 at 03:09 UTC, the
original controller's minimal export failed during host input staging with
`IsADirectoryError` on `/workspaces/rung1-inputs/exporter`, before QEMU.
The completed package and pool receipts remain successful. The failed export
receipt records exit1 after149.71985702496022seconds under
`results/measure-staged-ladder-20261030/01-minimal-verification-{command,status}.json`
and `01-minimal-verification.log`. This is the retained cached-argument
failure, not a compiler, upstream-verifier or JIT verdict. No admission totals
are inferred; the published compilation snapshot remains intact. The same
controller continued into network source compilation. The corrected on-disk
recipe applies only to a later normal invocation, which must also use the
completed generic backend handoff for all retained inputs before verification.

## Completed native24 source compilation

Question: can the completed matching configured-source compilation be reported
before its full-source export and image are ready?

Setup: IMAGE c4e789232c and cd7bd49718 hand off the completed canonical source
attempt at `/var/tmp/IMAGE/matched-compiled/compilation.json`, produced by its
immutable committed5c91 compiler tools. The native24 ELF, source modules,
configuration and existing supplied-matched-rungs inventory remain one
captured cohort. Native24 is Linux7.1.8 clang/LLD18.1.3 #24 built18:34:45UTC;
the modified source snapshot and repairs are recorded by the producer, with
no clean source identity asserted. The source outputs and extracted inputs
are retained in IMAGE's closed workspace archive.

The same `measure` command, using the new
[compiler-stage recipe](../../../archive/experiments/measure/rungs/01-minimal-matched-source/config.json), reads
those existing results and the matching native ELF. It performs no source
extraction, native rebuild, recompilation or inventory refresh. It starts no
parallel preparation/verification pipeline while the independent six-rung
worker remains active. The compiler-stage report and per-definition rows
are published in the [separate report](../../../archive/experiments/measure/rungs/01-minimal-matched-source/2026-10-30/analysis.md).
The ELF reader took2.7971033938229084seconds. Raw commands and outputs are
retained under `results/measure-native24-source-compilation-20261030/`;
the source compilation itself is retained by IMAGE under
`results/rung1-minimal/matching-cohort-full-source-compile.log`.

| Completed source-stage check | Result |
|---|---|
| Matching native/source inventory | Reused unchanged |
| Actual completed compiler receipt | Consumed by the existing reader |
| Six fields and per-definition rows | Published; later-stage fields unknown |
| Compiler, packaging, verifier, linker or guest invocation | None started by this stage report |
| Existing independent matrix worker | Continues its minimal-rung compilation |
| Startup and other-cohort reports | Preserved unchanged |

Limits: this establishes eBPF emission for the reported configured C
definitions. It supplies no upstream verifier acceptance, full-source image
placement, boot parity or live-replacement claim. No startup image rows are
joined to the new full-source compiler result, and no numerical gain is
inferred from earlier unknown compilation totals. Full-source verification
uses the supplied recipe only when it can run without a parallel pipeline;
the IMAGE manifest and ordered boot follow those actual results.

## LIVEAOT transaction records

Question: can the same measurement command consume LIVEAOT's completed
per-copy publication/restore contract while retaining the unsupported
original startup results?

Setup: [live-inputs.json](live-inputs.json) uses the existing inventory reader
for every supplied non-LTO startup module and the LIVEAOT native ELF. There
is no native rebuild. The separate [measurement recipe](../../../archive/experiments/measure/rungs/01-minimal-live/config.json)
consumes LIVEAOT's extended configuration, startup export and unchanged Linux
`hex_to_bin` source control. The source base is10101d3fb plus LIVEAOT's
ec9e70ba08 repair and its retained shared overlay; no clean source snapshot
is asserted. Native Linux7.1.8+ #5 built19:54:17 and AOT #6 built19:56:18 use
Clang/LLD18.1.3. The real KVM guests each have four CPUs and2GiB RAM.

The command first compares BusyBox and virtio stdout and stderr in separate
native/AOT guests, then invokes the existing LIVEAOT source replacement KVM
control. It adds no launcher or replacement mechanism. The reader joins every
required copy's resolved target/program and publication/restore record;
IDs remain local to their boot. Recorded image hashes must match the paired
boots, addressing the previously observed cross-image cohort drift. Source
output comparisons exclude only the observer's explicitly recorded entry-byte
prefix; the complete scalar output follows it. Entry bytes, launch commands,
verifier rejection/retry and transactions remain in raw evidence.

| Check | Result |
|---|---|
| Focused measurement/CLI controls |46 pass,0.90seconds |
| Paired native/AOT BusyBox and virtio stdout/stderr | Pass |
| Existing source replacement KVM control | All4 cases pass,34.42seconds |
| AOT per-copy publication and restoration | Confirmed; six fields and per-definition rows in the [separate report](../../../archive/experiments/measure/rungs/01-minimal-live/2026-10-30/analysis.md) |
| Runtime source/BusyBox/virtio phase stdout and publication/restore | Controls pass |
| Runtime separate workload stderr | Missing; running and live totals remain unknown |
| Earlier unsupported startup results | Preserved unchanged |

The completed AOT boot snapshot is retained before the live stage. A failed
runtime evidence join does not erase AOT running or its confirmed live rows;
the root result retains AOT/live pass and runtime evidence failure, and the
command exits1 overall. Total recorded stage time is51.86696427408606seconds.
Raw: `results/measure-live-source-20261030/`; focused controls:
`results/measure-development/live-record-controls-final.log`. The final reader
was checked against the retained KVM records with `--resume`; it did not
replay guests or change saved configs. LIVEAOT owns the
missing per-phase workload-stderr capture; loader diagnostics in `owner.err`
cannot be substituted for those streams.

Limits: this is a separate extended startup configuration plus a Linux-source
execution control. It is not the completed all-source rung and cannot support
a causal numerical delta against native24 or source8. Retired init/exit text
is not a post-boot replacement target. The scalar body executes during the
replacement; the resident startup helper is published and restored but not
called after boot to replace the hardware IDT. Trusted source still has no
verifier safety proof. Incomplete whole-source compiler receipts stay unknown.

The completed external native24 whole-export attempt with the rebuilt production
exporter failed before producing its full manifest or `functions.csv`. The
canonical verification receipt records exit1 after2281.3233463251963seconds.
The retained stderr ends with `x64_sys_call` rejected by both the verified
attempt and trusted retry: `-E2BIG`, `too many different kernel function calls`.
This is an upstream load-budget failure for VERIFIER to address generically;
it is not the earlier unresolved native-address JIT defect or the stale
exporter's tracing-target rejection. Evidence is retained under
`results/measure-supplied-minimal-matched-20261030/01-minimal-current-exporter-verification-kvm/`
and the canonical `01-minimal-verification-{command,status}.json` and log.
The earlier native-bindings attempt remains in its separate raw directory.
The input recipe and exporter integration are documented in IMAGE's
[current-exporter report](../../aot/a3d/rung1/current-exporter/analysis.md).

No completed whole-source admission table is available to the measurement
reader. No coverage totals are inferred from partial exported objects or
stderr, and the published original source-compilation report remains unchanged.
This handoff reads completed producer records only: it launches no measurement,
compiler, package, verifier or guest pipeline. The independent fresh matrix
compiler remains active with its originally cached recipe and producer.

IMAGE subsequently integrated the published dynamic callee-descriptor storage
fix into a separate build-time guest; its focused dispatcher JIT/export control
passes. The new whole-export attempt uses that tool guest with the original
native24 target object, source and oracle. These are distinct kernel builds;
see IMAGE's [dynamic-callee report](../../aot/a3d/rung1/dynamic-callees/analysis.md).
That attempt exited1 after705.8744763461873seconds. Its terminal diagnostic is
libbpf's unresolved strong extern `.str.380.10761`, followed by
`pipeline bug: load object-20226.o: -3`. This is an input/native-symbol
resolution handoff to IMAGE/STORAGE. The terminal failure is not an upstream
safety rejection and does not establish a native-tier verdict for that body.
The preceding missing tracing-BTF diagnostic is retained in the raw stderr;
it is not substituted for the final unresolved-extern failure.

Raw output remains under
`results/measure-supplied-minimal-matched-20261030/01-minimal-dynamic-callee-verification-kvm/`;
its command, status and pipeline receipt target `full-export-dynamic-callees`.
No full manifest or admission table was produced, so there are no new coverage
totals. The original source-compilation report and earlier failure records are
preserved. This update reads completed records only and starts no compiler,
preparation, verifier or guest work. The independent fresh matrix compiler
continues unchanged.

The operator corrected the per-rung build request on October 31: reuse one
build directory and retire finished outputs after publication. MEASURE moved
the network Kbuild tree to `/workspaces/measure-inputs/build` and removed the
other five expanded trees. Compatibility symlinks preserve the active
controller's cached objtool paths; these views share the same physical tree.
The active network source compiler and unfinished rung inputs were retained.

The finished minimal attempt's compiler and package outputs, native link
products and captured IR were retired after its compilation rows and terminal
host-export failure had been published. Original inventories, configuration,
root preparation receipt and copied top-level compiler/package JSON and CSV
records remain under `staged-rungs/01-minimal/`, including `stage-receipts/`.
Both published definition and compilation snapshots remain unchanged. No raw
results, cited or uncited, were deleted, and no historical measurement config
was rewritten to suggest its retired inputs still exist.

| Storage outcome | Bytes |
| --- | ---: |
| Removed expanded Kbuild allocations | 5488193536 |
| Removed finished minimal allocations, excluding retained metadata | 39673397248 |
| Total retired build-output allocations | 45161590784 |
| Net increase in free space during the deletion operations | 44349865984 |

The removed allocations total 42.06 GiB. Shared filesystem usage fell from
87% to 78%; concurrent writers explain why the net free-space increase is
smaller. The raw cleanup receipt is
`results/measure-development/single-build-cleanup-20261031.json`.
The existing preparation loop now handles each rung through publication and
retirement before starting the next, preserving its terminal receipt on
resume. All 44 focused controls pass, covering publication before deletion,
retained inventories and raw receipts, failed retry/publication preservation,
sequential reuse and resume without booting deleted outputs. Raw:
`results/measure-development/single-build-publication-final-unit.log`.
The first native-only KVM attempt ended while waiting at the existing memory
minimum and produced no guest result; its raw directory and log remain.
After available memory recovered to 24 GiB, a distinct native control completed:
`results/measure-development/single-build-native-control-20261031T0422/`.
Both arms use the same native32 image, with matching recorded image hashes;
BusyBox and virtio stdout and stderr comparisons pass, and both launches exit0.
This validates the focused native control without claiming AOT execution or
new coverage totals. The active older controller retains its loaded code;
future invocations use the corrected sequential lifecycle. Its completed
outputs will continue to be retired at their published stage boundary.

At 06:47 UTC, the maintainer requested immediate retirement of superseded
MEASURE build products during disk pressure. The old network Kbuild tree
was already captured into the active rung inputs. Its remaining derived
objects, intermediate links and caches were removed, retaining its configuration,
small build metadata and the exact objtool executable required by the cached
controller's export arguments. The physical build directory now occupies
1,032,192 allocated bytes; all six compatibility links still point to it.
The removal retired 1,171,828,736 allocated bytes (1.09 GiB), including the
small node pip cache. During the workspace deletions, measured free space
increased by 1,173,762,048 bytes; concurrent writers explain the difference.
Workspace usage was already 81% before this workstream's deletion after other workstreams'
retirement, and remains 81% afterward. The active network compiler's source,
IR, native capture and partially compiled outputs remain intact. Its partial
receipt continued updating, and the retained objtool hash is unchanged.
No raw results were deleted, and cited historical inputs and receipts remain.
Raw: `results/measure-development/measure-superseded-build-cleanup-20261031.json`.
This is storage retirement only, with no compiler completion or new coverage
claim and no code, guest or test invocation.

Conclusion: completed native, compilation, admission, boot and live stages are
published through the existing command as evidence becomes available. The
fresh native/source captures are complete for all ladder recipes. All-module
compilation in the fresh matrix has completed at the minimal rung; its existing
controller is packaging that result. The separate
native24 compiler stage is now reported; later matrix compilation, upstream
verification and ordered full-source boots remain open. Runtime totals await
the missing workload-stderr evidence.
No compiler, verifier, JIT, link or runtime mechanism is changed here.

The maintainer's October 31 UNITS handoff changes the remaining source
preparation recipe to `/workspaces/UNITS-inputs/compiler`, 16 CPU-affinity
workers and the existing command's default `/var/tmp/ebpfos-source-cache`.
UNITS records focused instruction comparisons and real KVM cache controls
in [its analysis](../../../archive/experiments/units/analysis.md). Its network diagnostic is not a
completed rung and supplies no MEASURE coverage values. This recipe retains
each fresh rung's own native ELF and all configured modules. At handoff,
the old network partial receipt contained about 94% of the extracted work
items, so the maintainer's near-completion exception retains that command.
Those partial records are scheduling evidence, not a numerical stage. The
old controller has cached its recipe and must be replaced at the network
boundary before the updated remaining-rung settings can take effect.

The recipe handoff passes all 44 focused measurement tests (0.94 seconds),
and input validation confirms the four remaining native ELFs and all source
modules exist. Raw validation is retained under
`results/measure-development/units-handoff-recipe.json` and
`units-handoff-recipe-unit.log`. No compiler mechanism changed and no new
KVM or source pipeline was started for this recipe publication. The UNITS
mechanism's focused KVM evidence remains in its own cited report.

The same controller completed the [fresh network compilation stage](../rungs/02-network/build-stages/stages/compilation/analysis.md)
on October 31 at 10:20 UTC; the existing measurement command published its
rows at 10:21 UTC. It consumed the fresh network ELF, full-LTO source and
both configured non-LTO startup modules with frozen `compiler-matched` tools
and two workers. Source compilation returned zero after
25901.941072067246 seconds; the native definition reader took
7.858065505512059 seconds. The six fields from that command are:

| Measure | Definitions |
| --- | ---: |
| Definitions | 28299 |
| Compiled | 28299 |
| Running as eBPF from boot | unknown |
| Verified | unknown |
| Live-replaceable | unknown |
| Native | unknown |

The compilation snapshot and per-definition CSV shards retain the earlier
definition snapshot. Raw commands and exit records remain under
`results/measure-staged-ladder-20261030/`; the reader output is
`02-network-measurement/`. This is host source compilation only, without an
upstream admission, JIT or guest execution verdict. IMAGE's supplied network35
and UNITS' cache diagnostic remain separate cohorts; their results are not
transferred here. The old controller has moved into network packaging with
its cached terminal producer and exporter-directory argument. Those active
inputs remain required. At the published terminal network boundary, replace
the cached controller before rung 3 so the remaining recipe selects UNITS,
16 workers and the shared cache. No extra pipeline or guest was started for
this completed-stage publication.

Network packaging then returned 1 after 391.0064921444282 seconds. The first
retained diagnostic shows the frozen `compiler-matched/census-unit` exiting
2 and printing its positional usage when current packaging passes
`--native-entry`. This is a host packaging interface mismatch before
upstream verification, not a source compiler or verifier rejection. The
compilation snapshot remains unchanged. Terminal raw evidence is retained
in `results/measure-development/network-packaging-failure-diagnostics.tar.gz`,
with the original stage command, status and traceback in the ladder raw run.
The failure is handed to IMAGE through this committed report.

The cached controller immediately entered filesystem compilation with its
old two-worker recipe. That superseded attempt and its controller were
terminated for the maintainer-authorized UNITS transition. The process
receipt is `results/measure-development/units-controller-transition.json`;
its original inputs and logs are retained in
`filesystem-interrupted-oldrecipe-inputs.tar.gz` beside that receipt. This
interruption supplies no compiler decision or completed coverage stage.
The remaining recipes now also select IMAGE's already-declared
`compiler-20261031-volatile` packaging/codegen/pool tools and production
`exporter-pools`, retaining UNITS as their separate source producer. No
source recompilation is requested to repair network packaging.

The handed-off census tool accepts the exact retained failing input and
`--native-entry` command (host control return code 0); this validates the
interface repair only, without a verification or execution claim. All 44
focused measurement tests also pass in 0.81 seconds. The raw control is
`results/measure-development/network-package-interface-control/`; the test
log is `units-terminal-recipe-unit.log` beside it. The required objtool is
retained byte-for-byte outside the reusable build at
`/workspaces/measure-inputs/objtool/objtool`, and the remaining export recipes
use that path so retirement of one rung's build cannot remove the next
rung's required tool. Its retention receipt is
`results/measure-development/retained-objtool-handoff.json`.

For the four retained native captures, the native-build command retains
its original compatibility build alias, resolving to the one physical build.
This matches the successful saved native command exactly, so normal resume
reuses it rather than rebuilding a captured native image after the work-path
correction. New source compilation still uses the retained ELF and modules;
future link work names the one physical build directly.

After the compilation and terminal failure publications were pushed, the
existing retirement helper removed the finished network build outputs and
marked its root receipt retired. Top-level stage records and inventories
remain in place; every raw result and the checked diagnostic archives remain.
The interrupted filesystem output was removed only after its full archive
passed integrity checks. Across those deletions, workspace free space grew
by 37.119167 GiB; concurrent writers and shared hard links limit attribution.
The summed per-output allocations are recorded separately and are not
claimed as uniquely freed blocks. Workspace usage then read 76%, with
109 GiB free. Exact operations are in
`results/measure-development/network-terminal-retirement.json`.

The normal existing prepare-ladder command restarted as controller 1597875
with the committed remaining-rung recipe and shared source-cache environment.
The two retired rungs are skipped. Native commands match their saved receipts,
so filesystem resumes its retained source inventory without rebuilding the
captured native image. The old controller receipt and console remain; the
new process receipt is `results/measure-development/staged-ladder-process.json`
and its console is `staged-ladder-units-prepare.log` beside it. Source
compilation, admission and boot for the remaining rungs remain unfinished.

The resumed controller actually launched source compiler 1601727 with
`--compiler /workspaces/UNITS-inputs/compiler`, `--jobs 16`, the filesystem
ELF and all three retained source modules. Its selected cache environment is
`/var/tmp/ebpfos-source-cache`; the observed command is retained in
`results/measure-development/units-filesystem-active-command.json`. This
confirms the handoff is running, without a filesystem completion or cache-hit
claim. The existing command also republished the same retained filesystem
definition stage while preparing those inputs; its earlier snapshot remains
within the same source/native cohort.

The resumed filesystem source attempt ended at 12:29 UTC on October 31
with return code 1 after 6350.90893812757 seconds. The recorded traceback
identifies the UNITS extractor for the first, linked-IR module as killed by
SIGKILL (9). No final `compilation.json` was published, and the producer
metrics record `complete=false`. This is an interrupted host extraction
attempt, without a compiler rejection, verifier decision or completed
numerical compilation stage. The earlier filesystem definition snapshot
remains unchanged; partial completed records supply no new coverage totals.

| Finished attempt evidence | Result |
| --- | --- |
| Filesystem source command | rc1; extractor killed by SIGKILL |
| Producer completion marker | false; final compilation manifest absent |
| Producer wall time / sampled peak process-tree RSS sum | 6346.692854219116 s / 26713739264 bytes |
| OOM attribution | unknown; cumulative cgroup oom_kill=1 has no starting counter or per-PID event |
| Packaging, admission and guest execution | not reached for this attempt |
| Isolation source command, ended 13:30 UTC | rc1 / 3594.0125122796744 s; linked-IR extractor killed by SIGKILL |
| Isolation producer completion / sampled peak process-tree RSS sum | false; final manifest absent / 29125234688 bytes |
| Isolation producer wall time | 3592.368582269177 s |
| BPF/controller observation, 18:01 UTC | controller1597875, compiler2392249 and extractor2392252 absent; no saved compile status |
| BPF final manifest / producer metrics | both absent; no compiler/verifier verdict |
| BPF partial receipt, last write 14:59:27 UTC | 2819603 bytes; progress only |

The raw command, exit status and traceback remain in
`results/measure-staged-ladder-20261030/03-filesystems-compile-*`; producer
metrics, partial outcomes and extracted source inputs remain under the
filesystem `compiled/` directory. The bounded observation is retained in
`results/measure-development/filesystem-units-interruption.json`. The
interruption is handed to UNITS through this report; no source mechanism or
worker limit was changed. All unfinished filesystem inputs are retained,
with no retirement or retry. The same controller automatically continued
to the retained isolation capture with UNITS and 16 workers. Its normal
preparation republished that same cohort's definition snapshot; those
metadata/CSV updates establish no new compilation or admission stage.
No additional pipeline, test or guest was launched for this evidence-only
publication. Remaining source completion and ordered boot comparisons stay open.

The same interruption class recurred in isolation: the retained traceback
identifies its linked-IR UNITS extractor as killed by SIGKILL, with no final
compilation manifest. The cumulative cgroup OOM-kill counter increased from
one at the filesystem observation to two at 13:32 UTC; without a per-PID
event this does not identify the cause of either kill. The isolation status,
traceback and producer metrics remain in the ladder raw run and its own
`compiled/` directory; the observation is
`results/measure-development/isolation-units-interruption.json`. UNITS owns
this recurring extraction interruption. No new numerical compilation stage,
admission or guest result follows. Both unfinished input sets remain
retained without retry or retirement. Controller 1597875 automatically
continued to BPF using its own retained native/source inputs and the declared
UNITS/16-worker recipe. Its normal definition-stage refresh is included here;
that same-cohort refresh supplies no new compilation verdict.

At 18:01 UTC the BPF controller, source compiler and extractor were absent,
and no matching preparation/source process was observed. Unlike the prior
two interruptions, this attempt has no saved exit status, traceback or
producer metrics: the compile log is empty, and no final `compilation.json`
exists. The partial receipt last changed at 14:59:27 UTC and is 2819603 bytes;
this establishes earlier progress only. The cause and termination signal
remain unknown. The current cgroup counters are zero, unlike the earlier
observations, so they cannot identify a causal event or negate those retained
observations. No OOM attribution is made.

The bounded observation and saved command are retained in
`results/measure-development/bpf-controller-loss.json`; the original process
receipt and raw command/log remain unchanged. This is a controller/source
interruption handoff, with UNITS extraction completion still pending. No
completed numerical compilation/admission stage, compiler decision or guest
result follows. All unfinished filesystem, isolation and BPF inputs, partial
outcomes, inventory, raw diagnostics and the stable objtool remain retained.
No restart, retry, new pipeline, test or cleanup was performed. The remaining
ladder and ordered boot comparisons are unfinished.

The maintainer's subsequent disk-pressure cleanup removed the remaining four
native-preparation helper binaries (`lto-sections.so` and
`namespace-private-bodies`) from the already-retired minimal/network rungs.
Their retirement markers remain, and no active command referenced these
helpers. Each file had one link: removed allocation and the immediate
filesystem free-space increase were both 573440 bytes (560 KiB). Concurrent
writers limit wider filesystem attribution. The deletion receipt is
`results/measure-development/superseded-retired-helpers-cleanup-20261031.json`.
The single physical build directory was already empty and the large
superseded minimal/network trees already retired. The remaining large trees
hold the cited unfinished03/04/05 inputs and partial outcomes; these, pending06
capture, historical cited inputs, all raw/receipts/inventory and the stable
objtool remain. No compiler, guest, retry or measurement was launched.

COMPILER's committed recovery handoff `d0ba3a9d22` now supplies IMAGE's frozen
`compiler-20261031-lazy` source profile and the current independent-module
error handling. Remaining03–06 recipes select that source profile and new
`compiled-lazy` output directories, including their normal packaging readers
and eventual retirement lists. The old interrupted `compiled` directories
are excluded from those retirement lists and remain unchanged. Native command
arguments, source module lists, 16 workers, shared cache, historical report
configs and completed01/02 recipes are unchanged. This distinguishes the
future source extractor from the earlier packager-only update.

| Recovery preparation | Outcome |
|---|---|
| Existing focused receipt/module/retirement controls | 3 passed; host only |
| Producer focused KVM evidence | Supplied by IMAGE's compiler-snapshot and COMPILER's module-extraction-isolation PoCs |
| New full extraction or measurement | Not launched |

The config comparison and storage observation are retained in
`results/measure-development/lazy-recovery-recipe.json`, with focused output
in `lazy-recovery-recipe-unit.log`. The prior unfinished filesystem tree alone
occupies about 33 GiB, exceeding the current roughly26 GiB workspace headroom.
Starting another retained full extraction under the maintainer's disk-pressure
request would compete with inputs that must remain. The recipe is prepared;
execution is deferred for storage capacity. No new gate, worker limit,
framework or mechanism change was added. These preparations establish no
recovery, coverage gain or attribution of the earlier process losses.
