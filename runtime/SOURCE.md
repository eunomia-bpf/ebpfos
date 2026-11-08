# Original-source lists on the common runtime pipeline

`python3 tools/rt.py source` (also `python3 -m runtime.link.source`) lowers an
explicit list of original LLVM units, verifies them, offers every complete-load
admission to the common entry compiler, and runs the emitted entries through
RT's named link service. It shares the existing compiler passes, writer-table
analysis, entry preparation, KVM transport and native differential workload.
There is no additional linker or per-function runner.

For trusted native versions, `native-build --units units.json.gz --functions
changed.txt` expands each source change into all computed containing entries;
it replaces `--roots`. Pass the same two options to `native-link` to require
every entry in the initial and appended manifests before loading code.
Multi-entry source modules require atomic publication; legacy ftrace units
refuse before switching. The inventory still records preparation, with private
ABIs, imports and missing patch sites as remaining linking limits.

`image --entry-units units.json.gz --entry-functions changed.txt` expands
that same source selection before reserving entry space, including containers
with missing patch sites. Discarded text still refuses. `check-native-unit`
exercises Linux's `lcm` and its inline caller through source-built native
generations, atomic publication, rollback and retirement; it uses ordinary
Kbuild module checks, including the configured final objtool pass.

Configured unmodified C sources can use the same command. A row supplies
`source: "/configured/source/fs/read_write.c"`, `source_build` (the matching
Kbuild directory), and `source_command: "fs/.read_write.o.cmd"`; pass
`--source-plugin TOOLS/source-boundaries.so`. The front end compiles each TU
once before extracting the named originals. This can resolve a stale incoming
record layout that relocation alone cannot fix; every body and entry still
needs its ordinary current-image checks. The [file replay](../experiments/rt-live/file-abi-analysis.md)
retains both the repaired layouts and new compiler/load/entry refusals.

The JSON or gzipped JSON manifest is a list of records:

```json
[{"id": 4413, "function": "nr_running", "source": "units/4413.bc.gz", "module": "kernel/sched"}]
```

Paths are relative to the manifest. Only these selected units are staged;
canonical whole-image IR, BTF and kernel images are borrowed in place.

Retained bitcode containing image-local instruction bindings also takes
`--source-btf ORIGINAL_VMLINUX`. The common typed image linker aligns those
bindings before lowering can replace the module's binding table. The source
and target prototypes must agree; no KOperation or verifier rule is added.
Configured C units already use the current image and skip this retained-IR
alignment. [Scoped file/pipe evidence](../experiments/rt-live/file-arrivals-analysis.md).

```sh
python3 tools/rt.py source \
  --manifest selection.json.gz \
  --compiler-tools /path/to/compiler-tools \
  --runtime-tools /path/to/entry-tools \
  --btf /path/to/vmlinux --image /path/to/bzImage \
  --native-set /path/to/native-set.def \
  --native-units /path/to/native-units.json.gz \
  --callsite-types /path/to/source-callsite-types.json \
  --runtime-inputs /path/to/runtime-inputs.json \
  --scheduler-load /path/to/scheduler-load \
  --work /path/to/owned-work --out /path/to/raw-results
```

Use `--compiler-source` and `--runtime-source` to select retained compilation
and entry-preparation sources with the selected tools. Preserve their relative
Python dependencies. Live switching always uses `tools/rt.py batch` from this
shared pipeline. `--memory-mib` (default4096) also sets both runtime guests,
matching source admission. The complete named catalog retains compiler and
verifier stops as non-emitted refusals instead of dropping those names.
The final summary's `runtime.linked_here` comes from checked acknowledgements;
it is a scoped peak active count,not a new-name or whole-image headline.
The runtime inputs have the same schema as `runtime.link.batch`: `sdk`, `libbpf`,
`authority`, `authority_load` and `source`. Named command files use the existing
RT service schema; `--commands` passes one through unchanged. Without one, the
shared runner links the prepared set, unlinks it and exercises both rollback
points, with a workload block at each point and a separate native boot.

`--through compile|verify|prepare|run` stops after a stage;
`--from-phase` resumes from the retained preceding receipts. Compile failures,
loader failures, rejected bodies, complete-load refusals and entry refusals
remain separate. Admission of a global body with a rejected caller does not
create an entry offer. The writer authority is the union of the original and
lowered units, and loader work is shared only when both object and authority
bytes match.

`--sample-size N` enables the existing removable entry counters for at most
16 entries. `--runtime-out` retains a second measurement without overwriting
the preceding run. Counts establish which compiled entries execute; they do
not measure per-call latency. The shared runtime's [measurement tools](MEASUREMENT.md) are the
cost interface. Linking a set uses successive named switch points; it does
not imply an atomic multi-function switch or reversal of workload data effects.

`--workload` selects a workload script and repeated `--workload-file` arguments
install its application files by basename, using the shared batch interface.
For example, [host/map_workload.cpp](link/host/map_workload.cpp) exercises ordinary
map allocation, update, lookup and deferred freeing without selecting or
calling kernel functions itself. Its pacing delay is not a quiescence proof.

The [22-function U replay](../archive/experiments/u-imports/shared-pipeline-20261018/analysis.md)
records real admission, entry refusals, two native comparisons and removable
counts. The two host tests cover the observed original/lowered writer-table
distinction and own-body/complete-load distinction; they claim no execution.

When refreshing original C with a relocated source tree,use `--source-tree TREE`
alongside the configured C manifest and `--source-plugin`. Saved source include
paths,forced headers and prefix maps move with that tree;generated configuration
headers remain in the saved build. Kbuild's saved absolute C input/relative object
pair locates the old root even if an archived build lost its source symlink or
that link points elsewhere. Other recipes use their existing source anchor;
an unlocatable refresh refuses. This prevents a fresh C file from silently
using stale source headers.
Name-only archive discovery uses that same saved-root resolver before mapping
source declarations into the selected tree. A restored or repointed build/source
link therefore cannot hide otherwise available configured recipes. Legacy
source-only recipes retain their existing anchor; ownership ambiguity and absent
C inputs still refuse. [Scoped KVM replay](../experiments/rt-live/named-source-20261019-01-analysis.md). Retained bitcode keeps its strict image/layout
checks;this option does not make an old layout acceptable.

A source-tree refresh uses the sibling `source-declarations.so` built by
`tools/componentizer/native_set/build-native-contexts.sh`. It retains extern
objects' actual C declaration types and tags,which Clang otherwise omits from
LLVM debug metadata. The LLVM source pass removes its temporary records before
lowering;ordinary native allocation,layout,field and call checks still apply.
No object is allocated from a declaration.

Without a per-unit native catalog,the source command uses its explicit
`--native-set` before checked pointer uses and protects each measured root
from native substitution. Other declaration lines stay unchanged. A supplied
per-unit catalog keeps its own scope and the same root protection. Retained
bitcode with image-local bindings also needs `--source-btf ORIGINAL_VMLINUX`;
fresh C units use the current image directly. All prototype checks still run.
