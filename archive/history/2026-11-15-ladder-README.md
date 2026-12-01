# A3d preparation

The completed native input intake and its limits are recorded in
[analysis.md](analysis.md), with verdicts and timings in [runs.csv](runs.csv).

Prepare all six configurations now, before waiting for AOT boots. The command
is python3 -m tools.eval measure --prepare-ladder followed by config.json.
The cumulative fragments are minimal, networking, filesystems, isolation,
BPF subsystem, and the retained full kernel configuration. They are resolved
by the kernel's own Kconfig, starting with tinyconfig and the shared BusyBox
and AOT fragments used by RUNG1; resolved configs remain with each rung's inputs.
The first preparation was cancelled because its allnoconfig base omitted
procfs, sysfs and the virtio devices required by the product workload. Its
cancellation receipt stays with the original raw logs. The superseded partial
build was deleted before restarting in the same build directory.

All native builds use tools.compiler whole-kernel build-source-image. The
current builds finished, and their native ELF definition tables and denominators
are ready. Their retained source modules produced inventory headers without C
body rows; source capture is handed to IMAGE, with raw decoded modules under
`results/measure-native-source-scope-20261030/`. These inputs do not establish
compiler coverage or complete original-source capture. The existing source
splitter supplies paths for C bodies actually present in its input, with
unit-file output disabled. The compiler pass processes that rung's own IR.
The final ELF and C
inventory define the denominator. Counts are never projected from a larger
rung. One expanded build at /workspaces/measure-inputs/build is reused for
all rungs; durable inputs live under /workspaces/measure-inputs/rungs/.
All native inventories and denominators are prepared before compiler passes.
Use `--inventory-only` with `--prepare-ladder` to stop after that first pass;
a later preparation invocation reuses those inventories. An interrupted
preparation retains its active stage, and a failed compiler pass keeps its
native inventory available.
Changing the supplied ELF or inventory path refreshes preparation. A resumed
stage reuses its receipt only for the recorded command; replacing that command
keeps the old output and verdict before running the requested reader.
Supplied images are read afresh on intake, including replacements at the same
path. Explicit fresh reads preserve earlier raw metadata and exit receipts.

The compiler pass invokes the shared current `tools.aot.compile_class` command
with the supplied RUNG1 compiler tools and the rung's own native ELF for type
data. Its `compilation.json` records feed the measurement reader directly;
failures before backend emission leave compilation unknown. Earlier
`*-compile.json` files retain the original frozen-WK preparation recipe and
are superseded by the commands in the current ladder config.
New failures go to the owning workstream. No verifier load or boot occurs during
preparation. Rung execution measures follow separately after the AOT image
boots and matches native. Full measurement and preparation remain in progress;
no denominator or compile count is claimed before its build completes.

These are preparation configurations, not completed distinct measurements. The shared
boot base already enables BPF, so the isolation and BPF configurations currently have
identical settings. They must not be presented as different configurations.
Final reports use the supplied product image and its own compiler receipts;
changes to the product configuration require corresponding native inputs.

Raw current preparation logs: results/measure-ladder-kvm-config-20261030/.
The cancelled preparation is in results/measure-ladder-20261030/. The earlier broad
measurement was explicitly stopped to reuse its one build for this ladder;
its raw output and negative exit remain under results/measure-2026-10-30/.

Run `python3 -m tools.eval measure` to measure every supplied rung. The default
configuration is this ladder; `--ladder` can name a different ladder and
`--config` can still name one supplied image recipe. Each rung supplies `measurement.json` in its
input directory, or names a recipe through its `measurement` field. Missing
recipes are printed as `awaiting_inputs`; they do not suppress another rung.
Actual measurements keep their independent daily
schedule and six-number reports under experiments/measure/rungs/. A completed substep is recorded as a Done row in
`docs/implementation.md`, even while its parent row remains open. That file
is the only source of completion events for measurement cadence; recipes
supply inputs. A newly completed row permits another attempt.
A missing
inventory records a failed input stage with unknown values, rather than
leaving the attempt labelled as running.

A rung may supply its completed native/AOT images without a `link` command;
MEASURE then reads that image and performs its own paired KVM comparisons.
This avoids rebuilding the supplied mechanism. The current focused unit
controls and retained v9 KVM comparison are recorded in [runs.csv](runs.csv).
The failed missing-image and early-clock controls remain visible there.

IMAGE's matching native rung is consumed by [supplied-inputs.json](supplied-inputs.json)
through the same `--prepare-ladder --inventory-only` command. Its native image,
ELF and kernel configuration remain in IMAGE's input directory; measurement
stores only its inventory and denominator under
`/workspaces/measure-inputs/supplied-rungs/01-minimal`. This preparation never
touches the active Kbuild directory. The existing source splitter writes the
inventory with C source paths for every module listed by IMAGE's
`source-modules.json`, including captured non-LTO startup C. An empty
unit-output selection disables unused bitcode files while retaining every
inventory row. The definition reader accepts the resulting list of tables.
The batch compiler's inventory lacks those source paths and is not substituted
for this input.

The supplied minimal recipe selects the existing serial result channel with
`boot.export_transport`: its kernel configuration omits the pagemap interface
used by RAM export. The measurement command forwards this choice to the shared
boot process without changing its parent environment or the kernel. The
initial RAM-export failure and the passing serial KVM control remain in
[runs.csv](runs.csv).

The [measurement recipe](../rungs/01-minimal/config.json) is attached to the
default ladder after IMAGE supplied its first startup-class AOT image. The
actual startup compiler receipts are consumed; missing receipts for other
source modules remain unknown. The first paired attempt completes native
workloads, but AOT has no guest completion after BIOS output. Its six-field
report and per-definition rows are in
[rungs/01-minimal/2026-10-30](../rungs/01-minimal/2026-10-30/analysis.md).
That failed attempt remains unchanged. After IMAGE completed the startup PIC
repair, the [second attempt](../rungs/01-minimal/2026-10-30-02/analysis.md)
boots both images and matches BusyBox and virtio stdout and stderr. This is a
startup-class result; the full-source rung remains open. Compiler receipts for
the other source modules and same-image live-publication evidence are pending.
The updated native-only KVM control matches BusyBox
and virtio stdout and stderr after the new module handoff; it establishes
neither AOT execution nor coverage. Its raw result is in
`results/measure-startup-native-kvm-20261030/`. Current raw input preparation is
in `results/measure-supplied-startup-inputs-20261030/`. Earlier input and
control records remain under `results/measure-supplied-rungs-20261030/` and
`results/measure-supplied-native-kvm-20261030/`.

The latest native intake uses IMAGE's `01-minimal-matched` source set after
its source/guest name-drift correction. The same supplied-input recipe stores
all module tables and its own ELF denominator in
`/workspaces/measure-inputs/supplied-matched-rungs/01-minimal`, separately from
the older measured startup inputs. Its native BusyBox/virtio control passes;
the matching full-source compiler/image handoff remains pending. The existing
startup measurement recipe is retained until that handoff supplies its actual
compiler and load records. See the current intake result in [analysis.md](analysis.md).

The maintainer's stage/runtime update is implemented by the same command.
`staged` recipes publish definition and compilation snapshots before a boot is
available; `verification_records` supplies actual upstream load tiers for the
build-time snapshot. A failed boot keeps those snapshots under `stages/`.
A `runtime` recipe invokes the existing verifier-first `image-workloads`
transaction against the same configuration's native kernel. Its six-field
report uses `running_ebpf_runtime` for the running metric and remains separate
from the AOT path. Workload stdout/stderr and actual publication receipts are
required for a positive runtime result. A `live` recipe reuses LIVEAOT's
existing KVM replacement control and reads its per-copy transaction records.
Positive live rows require actual publication and restoration, image hashes
matching the paired boots, and native-equal outputs. An entry-site record or
a loaded program alone supplies no live count.

The current matching startup run has a passing AOT comparison and a failed
runtime publication (`EOPNOTSUPP` after the actual verifier/trusted retry).
Both outcomes and the build snapshots are retained in
[the matching stage report](../rungs/01-minimal-matched/2026-10-30/analysis.md).
The completed old native preparations have now published their definition
stages through [prepared-stages.json](prepared-stages.json), using the same
command. Their incomplete source captures supply no compiler/verifier totals.
The main ladder recipe reuses `/workspaces/measure-inputs/build` for every
rung, using IMAGE's committed
`compiler-matched` tools. Fresh native captures, compilation of every supplied
module and upstream verification are configured for every rung; boot recipes
remain ordered by rung. Do not launch a duplicate preparation while the
recorded current preparation is active.

[live-inputs.json](live-inputs.json) intakes the separate LIVEAOT extended
configuration without rebuilding it. Its [measurement recipe](../rungs/01-minimal-live/config.json)
and [report](../rungs/01-minimal-live/2026-10-30/analysis.md) keep that cohort
separate from the unsupported original startup image. AOT live evidence is
available. Runtime phase stdout and publication/restore controls pass, but
separate workload-stderr records are missing; the runtime report remains
unknown rather than silently weakening the output comparison.

IMAGE's completed native24 configured-source result has a separate
[compiler-stage recipe](../rungs/01-minimal-matched-source/config.json) and
[report](../rungs/01-minimal-matched-source/2026-10-30/analysis.md). It reuses
the matching prepared inventory and reads the existing compiler receipt;
it launches no compiler, packaging, verifier, linker or guest stage. The
startup AOT placement rows are absent from this compiler report. Whole-source
verification/export and the matching full-source image remain pending.

The [fresh minimal compiler stage](../rungs/01-minimal/build-stages/analysis.md)
completed on October 31 at 02:20 UTC. The running command published its six
fields and per-definition compilation snapshot automatically, retaining the
previous definition snapshot. Its controller continues into packaging; later
admission and boot fields remain unknown. This fresh matrix capture is
separate from the supplied native24 and native32 cohorts.

The operator corrected the per-rung build request on October 31. The existing preparation command
runs native preparation, compilation and verification for each rung before the next.
After its build-stage report is published successfully, explicitly declared
build outputs are removed. Inventories, configuration, stage receipts, cited
CSV shards and every raw result remain. A resumed retired rung keeps its
published stage outcome and does not boot deleted images or rebuild silently.
The original running controller keeps its loaded code; its network compiler
is preserved, and its completed outputs are retired at the next stage boundary.
Old `builds/<rung>` paths are compatibility symlinks to the one physical build
for that controller's cached arguments. Saved report configs remain historical.

The storage correction retired 42.06 GiB of build outputs. The sequential
lifecycle passes 44 focused tests and a native KVM BusyBox/virtio control with
both stdout and stderr equal. That control uses the same native32 image in
both arms and supplies no new AOT or coverage claim.

The 06:47 UTC disk-pressure cleanup retired another 1.09 GiB of superseded
Kbuild outputs and pip cache. Only the required objtool executable and small
metadata remain in the shared build directory. The active network compiler,
all captured inputs, cited historical evidence and every raw result remain.
The cleanup receipt is recorded in the existing analysis and runs CSV.

The remaining source stages (filesystems through full) use the UNITS handoff
at `/workspaces/UNITS-inputs/compiler`, 16 workers from this host's CPU
affinity, and the source command's default shared cache at
`/var/tmp/ebpfos-source-cache`. Each command still consumes its own native
ELF and every configured LTO and startup module. Completed raw reports keep
their original compiler identities. At the handoff the network command had roughly
94% of extracted work items recorded, so it was retained under the maintainer's
near-completion exception. Its controller cached the old recipe; the updated
remaining-rung recipe requires replacing that controller at the network
boundary before proceeding, rather than claiming the active process loaded it.

The [fresh network compilation stage](../rungs/02-network/build-stages/stages/compilation/analysis.md)
completed at 10:20 UTC on October 31. The existing command published its six
fields and per-definition rows: definitions and compiled are both 28299;
the four later fields remain unknown. The old controller is packaging
network inputs. Its terminal boundary still requires replacement before
rung 3 so the updated UNITS recipe takes effect.

Network packaging failed before verification because the cached census-unit
rejected the current `--native-entry` argument. The completed source stage
remains published. The superseded controller and its newly started old-path
filesystem attempt were terminated for the UNITS transition; raw evidence
is retained. Remaining recipes select IMAGE's committed terminal tools
separately from UNITS source compilation, avoiding that known interface mismatch.

The network terminal failure and source rows are pushed. Its finished
outputs are retired, preserving inventory, stage records and all raw data;
checked archives retain compiler diagnostics and the interrupted old-path
filesystem inputs. The new normal controller 1597875 skips retired rungs
and resumes filesystem inputs with the UNITS recipe. Native captures are
reused through their exact saved commands.

The resumed filesystem source attempt ended with rc1 at 12:29 UTC on
October 31: its UNITS extractor was killed by SIGKILL. No final compilation
manifest or numerical compilation stage exists. The cause remains unknown;
cumulative OOM counters do not identify this process. All partial outcomes,
source inputs and raw diagnostics remain retained, with no cleanup or retry.
The existing controller continued to isolation with its declared UNITS recipe.
The completed-attempt evidence and UNITS handoff are in [analysis.md](analysis.md).

Isolation ended at 13:30 UTC with the same host interruption: linked-IR UNITS
extractor SIGKILL, rc1 and no final compilation manifest. Its inputs and raw
evidence are also retained and handed to UNITS. The same controller continued
to BPF; neither interrupted attempt establishes a completed numerical stage.

At 18:01 UTC the BPF controller/compiler/extractor were absent, with no saved
exit status, traceback, producer metrics or final compilation manifest. Its
partial receipt last changed at 14:59:27 UTC; this supplies no completed stage
or compiler/verifier verdict. Cause and signal remain unknown. The bounded
observation is retained in the existing analysis. All unfinished03/04/05
inputs and raw evidence remain retained; no restart, retry or cleanup was run.

The tested COMPILER recovery handoff is now selected for remaining03–06 source
attempts through the existing command. Separate `compiled-lazy` paths preserve
every interrupted `compiled` tree. Native inputs and16 workers remain the same.
The recipe has focused host controls and supplied producer KVM evidence;
execution is deferred because the earlier filesystem tree exceeds current free
workspace capacity while cited unfinished inputs must remain. No recovery or
new numerical stage is claimed.
