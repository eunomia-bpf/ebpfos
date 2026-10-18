# Complete-unit selection and the first pipe/allocation inventory

Raw: `results/rt-distinct-components-20261018-01/`.

The operator starts a fresh compatibility PoC at 2026-10-18 21:18 UTC, with a
six-hour deadline of 2026-10-19 03:18 UTC. Neither that PoC nor either complete
functional path is accepted by this step. The existing whole-image checked
union remains **3,568 linked names**; the 28 linked entries here are all repeats.
Calls, individual function differentials and per-call median/tail cost are
unmeasured. Separate native/compiled KVM workload outputs agree.

## A complete request cannot silently install a partial component

The shared named global/task service accepts `require_all: true` on link,
link_all and unlink. Every requested member receives its ordinary current-image
load and native entry/context checks before publication. Any refusal returns
-ECANCELED and preserves the binding set and rollback history. Eligible but
unpublished changes report component_incomplete while preserving their last
completed preparation stage. This introduces no ordinary-call operation and
makes no claim of atomic visibility for independent global entry journals.
It checks selection completeness, not cross-version semantic compatibility.
[Command](../rt-component-runtime/README.md).

The final native/compiled KVM pair validates an incomplete request at zero
bindings, then an ordinary partial selection of all 28 eligible entries. An
incomplete unlink preserves those 28 entries. Healthy unlink/rollback/rollback
finishes **28→0→28→0**, with 140 matching entry-byte observations and 56 decoded
direct targets. Every native prefix restores. Eight workload windows (one
native, seven compiled) have identical bytes. No entry observer was attached.
[Requests and replies](distinct-components-20261018-01-data/live/named-commands.csv),
[selection states](distinct-components-20261018-01-data/complete-selection.csv),
[entry checks](distinct-components-20261018-01-data/live/readback.csv).

An earlier KVM pair passes the same switching/control sequence but overwrites
the cold eligibility stage when refusing the whole request. The old report also
rejects expected negative command replies. Preserve that pair as complete-run;
it earns no independently published cohort. The final controller keeps the
completed stage, and the common reader checks the exact retained requests and
full replies, including expected errors. A later resident publication requires
an earlier matching candidate's actual cold-preparation receipt. Historical
tables without full command receipts still require success throughout. The
reader continues to reject fabricated active sets, missing restores, wrong
jumps, failed admission receipts and false hit counts. Nineteen relevant host
controls pass. No refusal is relabeled as a successful admission.

## Functional scope and actual failures

The native archive yields 454 symbol candidates in fs/pipe.c, mm/slub.c,
mm/page_alloc.c and mm/slab_common.c. Source extraction identifies **351 real
original definitions**; 103 assembler/linker labels have no C definition and
are reported separately. This is four source units, not a whole-image batch.
The pipe unit has 46 definitions,36 compile,6 completely admit and4 link. The
allocation cut has305 definitions,227 compile,33 completely admit and24 link.
These three allocation units do not establish the transitive allocation closure;
no complete-path denominator is inferred from these unit counts. One split_page
own-body admission is not a complete load and receives no complete-admission
credit. [Every symbol and stop](distinct-components-20261018-01-data/path-inventory.csv),
[counts](distinct-components-20261018-01-data/path-counts.csv).

The 28 bindings are four pipe helpers and 24 allocator/helper/probestub entries.
Neither pipe's read/write/create/lifetime path nor the allocation path has
become one complete verified unit. The refused complete request includes the
103 nonfunction symbols; excluding those does not remove the unresolved real
path members. Native-callee availability, callback target sets, assembly and
storage/type obligations remain. No native fallback or successful partial
selection is credited as a complete component.
[Per-name final outcomes](distinct-components-20261018-01-data/outcomes.csv).

## Fix the shared current-task producer class

Twenty-three of the 38 storage stops name current_task. The existing compiler
required a source template initializer before selecting the already checked
current-task read producer. That read gets its capability from the existing
L1 KOperation's checked return, independently of a source initializer. Select
it after actual native/source BTF and debug-type matching, before the separate
initializer-dependent storage binding. **No native storage binding, writable
field right or non-null assertion is added.** Direct/template writes remain
subject to the original initializer and authority checks. Wrong types, absent
debug information, unrelated sections/symbols, const/TLS objects and forged
metadata still refuse; repeat binding revalidates the actual image. Nine new
controls and all26 existing per-CPU symbol controls pass.
[Controls](distinct-components-20261018-01-data/producer-controls-final.csv).

A matched compiler-only replay of all23 affected originals advances **0→18
compilations**. Two now reach existing assembly refusals, two retain other
storage obligations and anon_pipe_write reaches an unresolved callback target
set. This comparison performs no new KVM admission or linking; it is not a
headline gain. [All23 results](distinct-components-20261018-01-data/current-task-class.csv).

The compatibility experiment proposes scalar converted-ID writes and bounded
stack-batched conversion/copy at the already-linked getgroups syscall entry.
Both read unchanged credential/group layouts. Before this repair both stop on
current_task. Afterwards scalar reaches the existing checked user-write binding
obligation, while batched compiles but its actual load refuses the absent
_copy_to_user declaration. Neither version is running or accepted. The pending
image adds only the two existing low-level user-write declarations, with all
original pointer/size/context contracts retained. An initial image-builder
launch used a frozen source tree as its git root and failed before build/KVM;
the retry uses the shared image entry point and a fixed kernel commit.
[Version progress](distinct-components-20261018-01-data/groups-progress.csv).

The executable image is L1 Linux7.1.8#6 at kernel ed435a749; Clang/LLVM18.1.3
and unchanged verifier limits are used. The original 454-source run uses the
frozen3ec4cbcff compiler plus landed first-stage source-control0acf73a4a.
The producer replay changes only the two plugins containing that binder. The
native oracle boots separately and loads no target graphs. The final control
pair and prior diagnostic pair are real KVM boots; the source admission guest
is a separate scoped KVM run. No new KOperation, verifier semantics, proof
budget, JIT, interpreter or code cache is introduced.
[Identities](distinct-components-20261018-01-data/identities.csv).

Disk: after the preceding evidence was pushed, retire the prior native-image
build (exact inventory in the previous step's image-build-retirement.csv),
retaining only the five byte-identical active inputs under
/workspaces/canonical/rt-single-record-20261018-03/. The two current RT builds
remain under3GB each and are active inputs to this step.
