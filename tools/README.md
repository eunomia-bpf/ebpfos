# Shared tools

Start with [the job-to-module map](../docs/code-map.md) to find the implementation to extend.

- [componentizer/](componentizer/README.md): source discovery, LLVM compiler passes and component preparation; command: `python3 tools/compiler.py`.
- [aot/](aot/README.md): source export and normal Kbuild image linking.
- [eval/](eval/README.md): evaluation commands and workload comparisons; command: `python3 -m tools.eval`.
- [kvm_guest/](kvm_guest/): guest transport and process ownership.
- [rt.py](rt.py): the command interface to [runtime/](../runtime/README.md).

Every compile, export or guest command goes through Pueue:

~~~sh
python3 -m tools.jobs submit --heavy --lane NAME -- COMMAND ARGUMENTS...
~~~

Use `--light` for a focused job under 2 GiB. Heavy jobs use the shared group resource rules.
The command uses the current working directory. Add `--commit HEAD` to record
the commit and export its frozen source when the worker starts, after the queue
retains the reference. `--cwd /path/to/snapshot/source` selects an existing
source snapshot instead. Each job and its descendants inherit
an address-space limit of 20 GiB per process through `prlimit --as`.
The submission prints the task ID and receipt path. Write that ID to the lane's
existing `wait-job` file and end the turn; its loop uses `pueue wait` to resume it.
`measure --rung` already submits itself, so invoke it directly.

Resume a rung after its producer stages completed with
`python3 -m tools.eval measure --rung 01-minimal --resume-from /path/to/trial`.
Use `--to source` to retain Source without starting preparation or guests, or
`--to export` to stop after A. `--resume-from` continues after the completed
Source, or directly at export when preparation and pools have also completed.
This retains that trial's completed Native and Source outputs, plus preparation
and pools when present. `--engine-image /path/to/image` records a separately repaired export
engine; it does not change which source cohort the compiled objects represent.

After a host-tool failure, the same tool stage can be resumed separately through
`python3 -m tools.aot.rung --prepare-tools --kernel-source SNAPSHOT/kernel
--source-root SNAPSHOT --source-state SNAPSHOT/../source-state.json
--work COHORT/build --inputs COHORT --out TRIAL/raw --jobs 16` in a queued job.
It installs shared artifacts into the cohort and records tool-stage completion
only after every required tool succeeds. Restarting the original frozen rung
then reuses Native and the completed tool stage without changing its sources.

Snapshots hard-link immutable files by Git object identity; generated outputs
stay writable and separate. Completed jobs remove their unreferenced snapshot
and private temporary directory. `python3 -m tools.jobs gc --dry-run` lists
retirement candidates; `python3 -m tools.jobs gc` retires them. Active tasks,
the latest completed Native and Source cohorts for each rung, accepted rung jobs and JSON
path references under `/workspaces/store/pins/` keep their dependencies.

Config and Native products are shared under `/workspaces/store/config/` and
`/workspaces/store/native/` by their consumed kernel/config/compiler inputs.
Queue request IDs and unrelated repository commits do not select another
Native build. AOT links serialize in the retained Kbuild folder while each
request keeps its own Source/preparation products and fresh guest trials.
Native uses `/workspaces/store/kernel/<kernel-tree>/`, a read-only Git archive,
so debug paths remain stable when the repository snapshot changes or is retired.
Native debug/macro paths and module identities use `/ebpfos/source` and
`/ebpfos/build`; the shared debug-path accessor maps these to the job's actual
roots when reopening files. Reproducible Kbuild timestamps avoid unrelated
version-string changes. Source's Native dependency records canonical BTF
types/prototypes/tags and variable linkage; code bytes and final addresses
belong to the existing export/link identities. `--to native` retains a Native
cohort for the committed incremental-identity experiment before Source work.
Guest inputs use the shared virtio disk stream; callers do not select an input
transport. The guest finds that disk by its serial and extracts with direct I/O.
The campaign uses one CPU slot (`heavy`) and one guest slot (`kvm`). Queue a
rung with `--to source`, then queue its `--resume-from SOURCE_TRIAL --after ID`
continuation; that continuation uses `kvm`. The next rung's Source depends on
the preceding Source task, so compilation and A+B can overlap. Both classes
use the heavy resource admission limits; small diagnostics remain in `light`.
Light jobs require 2 GiB available RAM and 2 GiB free disk/scratch; heavy jobs
retain their 12/20/15 GiB requirements. Completed Source/pool cohorts retain
their required products while GC retires duplicate frontend dumps and pre-pool
intermediates. The old kernel build scripts and root build targets submit to
the same queued rung command.
