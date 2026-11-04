# Retain source callback prototypes through component extraction

Raw: `results/rt-callback-source-20261019-01/`. The preceding pipe cut retained
round_pipe_size_ul's real source prototype on its provider but lost it on the
callback declaration created by stock recursive LLVM extraction. The strict
compiled-import check correctly refused that untyped declaration. Equal physical
scalar arguments did not establish a source contract.

The shared component-source path now uses the existing source-aware `units`
extractor with `--direct-call-closure`. It clones available actual direct-callee
bodies, including recursive edges, and uses its existing References materializer
for remaining callback declarations, globals and source contracts. Callback
bodies outside that direct closure still require a separately verified provider.
It invents no prototype for an unavailable extern and adds no native permission,
KOperation, verifier rule, budget or per-call operation. The source pipeline
consumes the prepared extraction inventory, so changed inventory IDs cannot
silently select a different root. [Host controls](../../archive/experiments/rt-live/callback-source-20261019-01-data/controls.csv).

## Same-image scoped replay

The **same76 original configured-C roots**, source recipes, image72/bb9c7a44d,
frontends, compiler0d3c5f9ab plus NULL64391e131 and runtime entry tools are retained.
Only units is rebuilt from its same frozen headers with the recorded patch;
other compiler binaries are reused. This is a pipe/allocation component cut,
not a whole-image batch. Actual build and execution commands, source selection,
compiler changes and identities remain in raw. Host controls pass:2 source
prototype/callback cases,9 lazy/eager/recursive extraction cases and37 shared
orchestration checks. They are diagnostics, not extra execution evidence.

The actual u2k_pipe_maxsz declaration now retains both !dbg and the original
source.value-abi. Its checked round_pipe_size_ul join changes **refusal→pass**,
then reaches the actual missing proc_uint_u2k_conv_uop BTF/registration boundary.
No missing prototype or registration check is bypassed. create_pipe_files also
advances from its old kernel-globals compilation stop to emitted code; it next
lacks simple_inode_init_ts. [Typed joins](../../archive/experiments/rt-live/callback-source-20261019-01-data/source-joins.csv),
[all paired outcomes](../../archive/experiments/rt-live/callback-source-20261019-01-data/comparison.csv).

**47→48 compiled;13→13 complete admissions;8 prepared;6 existing entries linked.**
All13 prior complete admissions retain. Missing imports, native-call permissions,
indirect target sets, pointer provenance, assembly and execution-context refusals
remain separate. [Refusal classes](../../archive/experiments/rt-live/callback-source-20261019-01-data/refusal-classes.csv).

Separate native and compiled KVM guests run ordinary BusyBox FIFO traffic while
the common named interface switches **6→0→6→0**. Thirty entry-word checks,
twelve decoded nonzero targets and six native-equal foreground windows pass.
Continuous background checks pass:241 native/2679 compiled.
The removable observer attributes **1888 compiled pipe_unlock calls**;the other
five linked entries have zero observed calls. These are workload differential
and binding checks,not per-function differentials. No new timing study or
per-call median/tail claim is made. [Readback](../../archive/experiments/rt-live/callback-source-20261019-01-data/live/readback.csv),
[function observations](../../archive/experiments/rt-live/callback-source-20261019-01-data/live/functions.csv),
[background checks](../../archive/experiments/rt-live/callback-source-20261019-01-data/background.csv).

**New linked names0**;frozen3552-name baseline unchanged,not a current whole-image
recount or simultaneous activation claim. New-link rate0/hour across155.864s
of source-through-runtime work. Complete pipe/allocation replacement and mutable
PoC6 remain unaccepted. The previously measured per-process getgroups clients'
benefit and adverse joint tails remain unchanged;this framework repair adds no
application-benefit credit. The next source/provider work must resolve actual
remaining dependencies through the same strict pipeline.
[Full interval](../../archive/experiments/rt-live/callback-source-20261019-01-data/interval.csv),
[guest revalidation rate](../../archive/experiments/rt-live/callback-source-20261019-01-data/throughput.csv).

Raw retains actual guest output,frontend/compiler/load refusals and typed joins.
All key CSVs are below1MB. Two RT build roots remain below3GiB each. No raw is
retired before the corresponding analysis/extract push.

After566f9f193 andthe predecessor analysis/CSVs are confirmed pushed,retire
2858 own inactive predecessor build/raw files/90,315,443 logical bytes.
Keep its76-root C manifest,verdicts,selection,typed-join failures andcallback
metadata diagnostic,plus the full current run/build. No foreign output is
removed. [Retirement](../../archive/experiments/rt-live/callback-source-20261019-01-data/retirement.csv);full
path/hash inventory is raw retirement.json.gz.
