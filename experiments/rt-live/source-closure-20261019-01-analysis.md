# Compose original source providers before complete-graph verification

Raw: `results/rt-source-closure-20261019-01/`. The shared named component pipeline
previously required every compiled provider to admit independently before a
BPF join. That cannot close a callback-taking helper whose actual caller supplies
its concrete callback. Original source composition now provides another checked
attempt for refused C members;it is not independent provider admission.

## Framework change

The source-aware extractor keeps a second provider view with actual source
inlining attributes,including explicit noinline. Its ordinary isolated-root
extraction remains unchanged. For refused members,one finite wave selects real
providers from the same configured-C cut and uses the existing source/physical
ABI comparer before joining. It creates no adapter,native registration or
permission. The complete source graph then reruns the full compiler,actual field
owner extraction,load driver and real KVM verifier. Existing admitted graphs
are left alone;failed compiler attempts retain their prior product and full
new diagnostics under source-providers/. Compiled failed loads report the new
graph's actual stop. Retry updates use explicit IDs so another source version
with the same function name is preserved.

`compiled-imports --source-closure` makes only newly imported function definitions
local to the isolated source graph. Caller definitions and shared data linkage
remain intact;escaping function values remain real uses. Ordinary LLVM
optimization can specialize concrete callbacks and remove unused helper exports.
Default BPF joins keep their existing behavior. There is no new verifier rule,
budget,KOperation,per-call operation or project-specific verifier/JIT/cache.

## Controlled scope and actual results

The exact preceding76 pipe/allocation roots,IDs andrecipes retain. Their saved
load failures request3 real providers:proc_uint_u2k_conv_uop,
simple_inode_init_ts and__trace_set_current_state. Original bb9c7a44d source is
replayed through retained configured recipes on the same image72.
Standalone proc_uint_u2k_conv_uop really refuses its open indirect target set;
the other2 retain missing native-boundary interfaces.
[Provider requests](../../archive/experiments/rt-live/source-closure-20261019-01-data/providers.csv).

The first79-member run tries source joins without localizing imported exports:
35 attempts,34 typed passes,1 typed refusal,8 emitted candidates and0 new complete
graph admissions. u2k_pipe_maxsz's typed source join passes,but its retained
public helper body still has an open callback formal. The corrected arm reuses
**byte-identical79 compiled input receipts andthe same original source-provider
units**,then enables source-closure linkage.35 attempts/34 typed passes now
emit9 candidates,one newly passing its full KVM graph check.
[Class counts](../../archive/experiments/rt-live/source-closure-20261019-01-data/source-classes.csv),
[before attempts](../../archive/experiments/rt-live/source-closure-20261019-01-data/before-source-attempts.csv),
[after attempts](../../archive/experiments/rt-live/source-closure-20261019-01-data/after-source-attempts.csv).

**79 selected,48 compiled,13→14 complete graph admissions,8 prepared,6 existing
entries linked.** u2k_pipe_maxsz's composed graph includes the actual
round_pipe_size_ul andproc_uint_u2k_conv_uop bodies. All13 earlier complete
admissions retain. The remaining8 emitted source candidates still fail actual
pointer,mutex/reference or native-call checks. fasync_helper's source join still
refuses kmem_cache_alloc_noprof's incomplete source argument records despite
equal physical registers;that strict check is unchanged.
[All paired outcomes](../../archive/experiments/rt-live/source-closure-20261019-01-data/comparison.csv).

The new graph's entry preparation refuses missing_source_or_native_entry.
Actual image ELF inspection finds proc_uint_u2k_conv_uop but **no native
u2k_pipe_maxsz symbol**. It cannot be activated at an absent original entry.
No linked-caller coverage is established for it in this cut. This is composed
graph admission,not a new original-entry or WK own-body admission claim.
[New graph andentry refusal](../../archive/experiments/rt-live/source-closure-20261019-01-data/new-complete-graph.csv).

Each arm uses separate native andcompiled KVM BusyBox runs,with continuous FIFO
traffic across the same common named **6→0→6→0** switch. Across both arms,
60 entry-word checks,24 decoded nonzero targets and12 native-equal foreground
windows pass;all background checks pass. Compiled pipe_unlock observations are
1898 before/1860 after;the other5 entries have0 observed calls.
These workload/binding checks are not per-function differentials or timing.
No new timing study is run;per-call median/tail andbinding price are unmeasured.
[After readback](../../archive/experiments/rt-live/source-closure-20261019-01-data/after/live/readback.csv),
[before readback](../../archive/experiments/rt-live/source-closure-20261019-01-data/before/live/readback.csv),
[background counts](../../archive/experiments/rt-live/source-closure-20261019-01-data/background.csv).

**New linked names0**,new-link rate0/hour;frozen3552-name baseline unchanged,
not a current whole-image recount. Complete pipe/allocation components and
mutable PoC6 remain unaccepted. The preceding per-process getgroups result and
its adverse joint tails remain unchanged;this framework step adds no application
benefit credit. [Full intervals](../../archive/experiments/rt-live/source-closure-20261019-01-data/interval.csv),
[after refusals](../../archive/experiments/rt-live/source-closure-20261019-01-data/after/refusal-classes.csv).

## Controls and retained failures

Forty-three shared orchestration controls pass,including explicit version
retention,typed refusal,failed compile/load andalready-admitted caller controls.
Twelve extraction cases retain real prototypes andoriginal inlining behavior.
The new real-C closure control checks byte-identical default linker output,
closed callback dispatch,external shared data,1025 host return/state pairs and
continued refusal of mismatched source types. These are host diagnostics,not
extra KVM evidence. Its initial O1 fixture had already specialized its helper
before extraction andlost the intended unspecialized provider cut;the failed
assertion is retained in initial-after-controls andsource-closure-control-initial/.
The corrected control uses ordinary unoptimized C with optnone disabled;no
product source or executable IR is rewritten to repair that fixture.
[Controls](../../archive/experiments/rt-live/source-closure-20261019-01-data/controls.csv).

The between-arm ID-key repair has no effect on these79 unique names;raw
mapping-control.json.gz checks old/new mapping equality for both actual candidate
sets. Raw retains all source/ABI/compiler/load failures andnative/compiled
outputs. Key CSVs are each below1MB. Two RT build roots remain below3GiB each;
old owned outputs are retired only after their analysis/extract push.

After60dbe85f4 andthe callback-source predecessor analysis/CSVs are confirmed
pushed,retire2979 own inactive predecessor files/139,287,429 logical bytes.
Keep baseline manifests/verdicts,typed refusals andearlier metadata diagnostics;
all current79-member source inputs andboth KVM pairs remain. No foreign files
are removed. [Retirement](../../archive/experiments/rt-live/source-closure-20261019-01-data/retirement.csv);full
path/hash inventory is raw retirement.json.gz.
