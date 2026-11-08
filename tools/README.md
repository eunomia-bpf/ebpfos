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
Images are built only by `tools/aot/tree.mk`, through the queued
`experiments/edit-loop/pipeline_run.sh`. `make kernel-image` (also
`make busybox-kernel`) submits that path for `RUNG` in the shared
`/workspaces/store/trees/edit-loop-native` tree.
`tools.eval measure --config TREE/inputs/measurement.json` consumes its
generated outputs; it does not build a rung.

Snapshots hard-link immutable files by Git object identity; generated outputs
stay writable and separate. Completed jobs remove their unreferenced snapshot
and private temporary directory. `python3 -m tools.jobs gc --dry-run` lists
retirement candidates; `python3 -m tools.jobs gc` retires them. Active tasks,
the latest completed Native and Source cohorts for each rung, accepted rung jobs and JSON
path references under `/workspaces/store/pins/` keep their dependencies.

Config products are shared under `/workspaces/store/config/` by their consumed
kernel/config/compiler inputs.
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
belong to the existing export/link identities..
Guest inputs use the shared virtio disk stream; callers do not select an input
transport. The guest finds that disk by its serial and extracts with direct I/O.
