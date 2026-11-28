# Release bootstrap regression2151

Question: does the retained Native ext4 callback regression finish with the
corrected release/retirement component published globally for the guest lifetime?

Setup: the frozen image and prepared2470 package, original11 segments/10
transitions/30s commands, retained will disks; no candidate userspace FD holder.
Job2151/trial1795836213170806412 runs03:23:33--03:55:29UTC and returns0.

| observation | result |
|---|---|
| completed segments/transitions |11/11 and10/10|
| trusted candidate programs |842|
| entry publication/restoration |800/800|
| operations publication/restoration |36/36|
| publication/restoration/detach errors |0/0/0|
| HTTP/Redis request errors; key mismatches |0;0 of8000|
| loader-after file writes |100 complete|
| repair members live and after rollback |entry_retire_work prog8;entry_release_work prog6|
| candidate program inventory live/rollback |842/166;676 no longer listed|
| callback constructor/queue/process probes |3/3 EINVAL|
| release probes |10/10 EINVAL|
| workqueue events in live/rollback captures |0/0|

The global bootstrap link1 has two members,detached=false,owned by image-link
PID64 in before/live/rollback links.begin snapshots. bootstrap-publication
is a pre-completion snapshot while this owner remains alive; its false
publication_attempted field is not a final detach result. The repair was
published, but registration and a successful regression do not establish
that its release functions executed. The100 file writes do not establish
ext4_end_io_rsv_work execution. No work-address/inode/BPF/loader-exit join is
available after the failed probes and empty workqueue traces.

Rollback retains166 candidate programs, including ext4_alloc_inode166 and
ext4_destroy_inode164, beside repair2 and map-create1. This does not prove
whole-graph retention;676 other candidate programs are absent. Safe early
reclamation and the callback execution witness therefore remain open.

Fresh read-only result review: workload run valid; tested release/callback
hypothesis inconclusive; dependency-only evidence; mechanism boundary. Do
not close the release blocker or resume the agent loop on this result.

All top-level raw files are beside this report. guest-output.tar.gz holds
the complete guest export, including capture/ and callback-witness/. Raw
store path remains /workspaces/store/trees/edit-loop-native/raw/driver-upgrade/
20261128-verify-ext4-release-bootstrap. No raw file was deleted. Independent
normal/site diagnostics remain in component/results-2145,including2150.

The frozen entry_alloc initializes delayed-work function pointers directly:
entry_release_work at +0x63 and entry_retire_work at +0xb6. The shared
publication path redirects direct calls, while those stored callback values
still name Native bodies. Publishing only the two worker roots therefore
does not establish coverage of the queued workers. The next component also
carries entry_alloc, so its future work records can reference the corrected
callback bodies. Production IR/relocations must establish that closure before
running another callback regression. The completed2151 workload is retained;
its zero errors do not repair the missing callback coverage.

Producer2166 completed0,but its entry_alloc stores still use
__ebpfos_native_address references for both original worker names. That
production does not repair callback coverage and no regression was run on
it. The corrected component uses private callback names and the same
entry_alloc root. The existing experiment producer now inserts such helper
definitions before the replaced root; it does not alter the image or the
publication mechanism. The private names are required to preserve actual
component function pointers instead of canonical Native addresses.

Producer2167 also completed0,but selected only entry_alloc for compilation,
so both private callback definitions were excluded and their address uses
became unresolved Native-symbol relocations. No guest was started with this
package. The producer now compiles every supplied definition while selecting
only --roots for publication,matching source_proposal's existing separation
of functions and targets. This retains the supplied private providers in the
component closure without publishing them as independent image entries.

Producer2169/trial1795840036910526426 completed0. The entry_alloc load IR
contains both private callback definitions and stores their actual function
references:0 Native-address relocations for either helper. Both definitions
and their caller therefore form one trusted component root. This corrects
the missing worker-pointer coverage of2151/2166/2167. Full production,
selected requests and load IR are retained under closure/. The next retained
callback regression uses this component before candidate publication,with
the original11 segments/10 transitions/30s commands and no userspace candidate
FD holder. Normal/site diagnostics are beside publication,not a gate.

Corrected callback regression2171/trial1795840152131441094 started04:29:12UTC,
using2169's single entry_alloc component before candidate publication. The
original2470 package,11 segments/10 transitions/30s commands and will disks
are unchanged. Its normal replay2174 and site review2175 are queued beside
publication. The selected requests are retained under closure/. No new
callback,retention,restoration or completion result is available yet.

Closure diagnostics2174/2175 completed0. Original entry_alloc verifies
(load_error0),site accepted/pending0. Corrected closure normal-load rejects
-22/global_linkage at instruction20;site rejected/pending418. Full diagnostic
raw is retained in closure/sites-2174. These results do not gate trusted2171,
which is still running;no callback completion claim follows from them.

## Corrected release closure2171: retained publication and callbacks

2171/trial1795840152131441094 completed0 at05:03:16UTC. The original eleven
segments and ten transitions completed;loader,build,pgbench and pg_check all
returned0. Entry publication/restoration is800/800;operations36/36;publication,
restoration and detach errors are0/0/0. The single entry_alloc repair remains
on global link1,detached=false,in before/live/rollback snapshots. The trusted
candidate has842 loaded programs,with800 published programs.

Joining each receipt copy's publication flag and program ID to both inventories
shows800/800 published programs still present after rollback,0 published
programs lost. Every614 distinct live entry-link member also remains. The42
missing programs all have publication=null;they are not the published graph.
This corrects the previous800/842 inventory ambiguity. Retained published
JIT bytes total24217537 and reported memlock bytes14647296;these are different
program-info quantities,not total guest physical memory. The kernel journal
retains the published graphs without a userspace candidate FD holder.

The live/rollback trace-file snapshots are empty because trace_pipe streams
those events into the retained serial capture. Reading that stream supplies
1119 queue/start/end triplets for BPF ext4_end_io_rsv_work,with0 unmatched
events. After CS2_CALLBACK_POST_LOADER there are100 complete triplets on10
work addresses. The callback address exported from ext4_alloc_inode program164
is exactly the sole enabled workqueue filter address. This is positive BPF
callback execution after the original candidate loader exited,alongside
100 completed file writes. callback-events.csv retains all3357 parsed events.

Ten release probes and three callback constructor/queue/execute probes still
fail with EINVAL. The constructor inode/work join is unavailable;the record
does not assign a work pointer to an individual kept inode or claim complete
callback coverage. Existing upstream workqueue events were enabled and supply
the positive execution evidence above despite those separate failed probes.

The requested bounded release/retirement correction is now published live
and its retained regression completes,including the post-loader callback
witness. It deliberately retains code for the guest lifetime,not an eventual
reclamation proof. Normal/site2174/2175 remain beside trusted publication:
original entry_alloc verified/site accepted;corrected closure-22/global_linkage,
site rejected/pending418. No verifier verdict decided publication. All top-level
raw,full guest export,queue receipts,per-program retention CSV and summary are
retained under closure/run-2171. The agent loop remains paused because the
case3 scoped publication repair is still open;no regression was repeated.
