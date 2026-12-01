# Concurrent Git operations needed explicit-path commits and retries

November27 commit 03c40ede30 repeats the shared-document race: staging the
whole todo after inspecting its diff captured VERIFY's concurrently added
block-index preparation paragraph. Its bytes remain unchanged and VERIFY's
4952922fd9 supplies the companion sources and validation ownership. The
subsequent shared todo publication uses the existing owned-row helper;
explicit ordinary paths are reserved for that step's complete owned files.

The same result publication0d68340c1f reveals a separate index-restoration
bug: an ordinary pathspec naming sites-1997 commits its leaves correctly,
but ls-tree returns a tree for that directory and update-index --cacheinfo
expands it without a separating slash. The live files and commit remain
correct;only the restored shared index has concatenated leaf paths. Repair
those exact owned index entries from the live evidence,then expand ordinary
pathspecs into concrete index leaves before restoring them. The existing
real-Git gitlink/foreign-stage control also exercises nested evidence and a
space-containing filename;no additional test case or refusal rule is needed.
Queued host control1998/trial1795759325344140973 on9fd3c331a9 passes the
extended existing test in0.602s (rc0). The actual report1997 index is repaired;
all its original leaf files and the committed evidence remain intact.
The [control record](../../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/shared-checkout-1998/result.json)
is a real local-Git result,not KVM or a kernel execution claim.

The [October31 draft-merge repair](../../../archive/experiments/p-compiler/publication-draft-merges/analysis.md)
finds that the publication helper also refused disjoint incoming and pending
changes in the same file. The existing integration function now uses Git's
three-way merge separately for staged and unstaged trees, then updates the
checkout and installs the preserved index. Both merges finish before working
files change; real conflicts still leave HEAD, index and drafts untouched.
Existing host controls and the same controls with real Git in KVM pass. The
actual role-table conflict still needed an explicit resolution retaining
incoming roles and pending removals; the helper does not guess that intent.

On November24 an incoming gVisor source path was already present as another
worker's untracked file. Both rebase and the integration helper stopped at
the collision. The existing helper now includes only incoming-path untracked
collisions in its private working draft. Git adopts identical additions
without rewriting the file; distinct add/add drafts keep Git's conflict
result and leave HEAD, the shared index and local files untouched. Unrelated
untracked paths remain outside the snapshot. The existing real-Git control
covers these additions alongside preserved staged and unstaged tracked edits.
Host queued control1543/trial1795563559832032094 returned0 (one existing
real-Git test, 0.469s); the actual shared checkout then integrated successfully
through the same helper. Evidence: [control receipt](/workspaces/store/trees/edit-loop-native/raw/source-layout-20261130-queue-records/queue-records/experiments/usecases/uc2-agent-self-change/will-agent-20261124/shared-checkout-1543/receipt.json).
A later identical incoming addition differed only in its executable bit.
The existing integration function preserves the incoming index mode and
local working mode separately. Rebuilding its temporary index lost cached
stat information in control1609; preserving those exact index bytes fixed
the foreign-draft refusal. Existing real-Git control1610 passed both mode
directions and distinct-content refusal. The actual integration preserved
the other worker's content, mode, inode and mtime. Evidence:
[control and failed attempt](../../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/shared-checkout-1610/result.json).
TEST subsequently found an older negative publication test still expecting
non-conflicting dirty divergence to refuse. The existing case now checks
successful integration, both retained histories, uncommitted draft layers and
receipt completion; genuine conflict controls still reject on host and in KVM.

On November 13, VERIFIED's kernel publication used mutable `HEAD` after the
26-case sample passed on `16ad7509b3`. KOPS committed `90628abb31` between the
inspection and push, so the push also published that untested successor. Keep
the tested Git commit in the existing execution record and name that commit
explicitly in the push refspec. A clean checkout and a preceding HEAD read do
not identify what a later mutable-HEAD push will publish. Preserve the sequence
in lane notes and complete the successor's queued tests; never rewrite history.

The [October31 AUDIT-011 repair](../../../archive/experiments/audit/audit-011/analysis.md) identifies a later lane merge that moved HEAD and replaced its index but deliberately left working files unchanged. Coordinator commits created with a private index did not touch the checkout; the later lane integration left clean rule/design files at old versions. The existing publication path now refreshes clean files with Git's worktree-aware tree update while preserving staged and unstaged drafts. Fast-forward, divergent-history and real dirty-overlap controls pass on the host and with actual Git in KVM. Existing dirty files remain with their owners; the repair does not guess which old draft is stale.

P C4 repeats the shared-file trap: kernel commit `c2fe0b523` includes pending
record-return edits from `btf.c` and `verifier.c` before their companion headers
and precision tracking were committed. Preserve the committed code and complete
the companion change; the [lane CSV](../../../experiments/p-compiler/results.csv)
retains the actual compiler, kernel build and KVM outcomes.

The [P callx publication and CSVs](../../../archive/experiments/compiler/p-callx-20261027/analysis.md) exposes two private-index edge cases before either could enter a commit: default rename detection omitted the old paths of two staged test moves, and an already-staged owned test edit overlapped another lane's adjacent main-block deletion. Enumerate both rename paths with --no-renames; retain the separately reviewed staged bytes when the owned edit is already present. Real Git controls cover both cases, submodule gitfiles and preserved foreign staged/working content. Compiler inputs and KVM results are unchanged.

The [October21 WK audit-order repair and CSV](../../../archive/experiments/wk-whole-kernel/headline-audit-order-20261021/analysis.md) catch an earlier exposure: report generation updated shared STATUS before its saved-record audit, letting a concurrent owned checkpoint publish the new counts early. The later audit passes unchanged. Keep prospective pages compressed inside their run; only the existing post-audit publication installs the shared headline and CSV. All69 batch host controls pass, including preservation of prior shared pages across a failed audit; no compiler or KVM rerun is needed.

The [October21 WK storage report and CSV](../../../archive/experiments/wk-whole-kernel/scratch-storage/analysis.md) record another occurrence: a clean shared batch driver acquired concurrent leaf-link edits between the first edit and a delayed whole-file publication. Commit802431277 therefore includes both changes. Preserve the concurrent code; sixteen related host controls pass, and P’s0dc40669e supplies the compiler step. Save the task patch immediately and publish that patch for shared files rather than staging their later live contents. SECTION repeats this on October31: concurrent exporter-cache edits arrived while explicit-path private-index staging waited. Commit f9857c0608 captured them; a578ba7c93 removes only their committed hunks and leaves the owner’s working changes intact. The private index isolates paths, not later edits within those paths. The saved owned patches, correction, focused unit and actual KVM receipts are recorded in [SECTION results](../../../experiments/aot/section/results.csv). The [October22 qualified-reader CSV](../../../archive/experiments/p-asm-files/qualified-reader-objects-20261022/comparison.csv) repeats this within a blocked publication chain: later edits change a new header and its test before their earlier verified step can commit. Reconstruct the earlier exact bytes from the saved owned delta, check their original hashes, and publish those snapshots first; keep the later live edits for their own commit.

The [October19 scoped-loss publication](../../../archive/experiments/wk-whole-kernel/scheduler-loss-refresh/analysis.md) finds that absolute filesystem pathspecs work for git add/commit but fail as the path after COMMIT: in git show. Phase16534176e was already pushed; its393 selected path readbacks all match after repository-relative normalization, with no selected digest changed. The common publisher now normalizes absolute submissions and object readbacks, removes old absolute aliases when the same file is resubmitted, and retries the same legacy committed phase. Twenty real local-Git controls pass, including stale-content refusal and no extra commit during retry; eight owned-row controls still preserve foreign staged and working hunks. This repairs a path-format bookkeeping failure, not changed experimental outcomes or an excuse to skip digest checks.

The [completed October19 deployment readback](../../../archive/experiments/eval/sqlite-process-agent-20261019/paginated-retirements.csv) repeats the flat-to-paginated export trap:the first full pair replaces pairs.csv andselection-api.csv,but their earlier queued hashes still name missing files. Submit their explicit retired pathspecs with the new<=1MB parts. Its [push recovery](../../../archive/experiments/eval/sqlite-process-agent-20261019/publication-recovery.csv) separately retains a remote temporary-pack unpack refusal;the existing durable committed receipt retries the same commit successfully. Neither repair reruns a guest orchanges measured data.

The [October19 deployment publication controls](../../../archive/experiments/eval/sqlite-process-agent-20261019/publication-controls.csv) catch a consequence ofreserving an owned-document phase:the document could publish while every queued census/headline table waited another30minutes. Opt-in coalescing takes the already explicit,digest-checked queue underthat same phase lock. Shared documents still publish onlyowned hunks;declared whole-file owners such as WK STATUS maypublish their complete current page with its tables. All8 real local-Git controls pass,including foreign staged/working preservation andstale queued-data refusal before commit. No publication-rate increase orcompiler/KVM restart isneeded.

The V address-regression readback a513c3e17 repeated this trap:an ordinary
commit also consumed an EV performance lesson already staged in the shared
index. Correction b360ed7df removes only that foreign committed hunk while
leaving its live text and staged contents with the owner. Inspect the complete
staged name list and stop on foreign paths;explicit earlier add commands are
not an ownership boundary. The follow-up uses a temporary index containing
only the owned lesson/evidence paths and extends main with a compare-and-swap
of its observed parent,so concurrent commits cannot be replaced. Evidence:
[readback and retirement](../../../archive/experiments/v-verifier/ENTRY-ADDRESS-REGRESSIONS-20261019/analysis.md).

The November4 stale-index recurrence in KOPS972de5dc29 removes the intervening
CODEGEN261e73cb3b fork workload and its records. Owner correctionfa178d4ad9
restores them without rewriting main. TEST's exact published-source KVM fails
on the removed mode; the restored source passes native/AOT execution. Retain
the observed parent when preparing a private index and reject publication if
it moved, as in the existing owned publisher. A private path selection alone
does not preserve commits made after that index was prepared. The causal
commits, raw failure and repaired execution are recorded in
[TEST qualification](../../../experiments/testclean/analysis.md).


The [NULL-entry publication readback](../../../archive/experiments/v-verifier/ENTRY-NULL-DEPENDENCIES-20261019/publication.csv)
records an index-replacement failure after cleanup commit e1dddbadd:the
temporary index was under `/tmp`,so atomic rename into `.git/index` failed
with EXDEV(18). Creating the preserved index inside `.git` repaired only the
four owned entries before pushing;both foreign staged paths survived.
An atomic index replacement needs a temporary file on the same filesystem.
This was a host publication repair,with0 KVM/compiler runs.

The [October19 packaged SQLite continuation](../../../archive/experiments/eval/sqlite-cli-agent-20261019/first-price/analysis.md)
finds live RT acceptance-table edits while WK's row needs publication. The
outside-owned-row comparison refuses whole-file staging. The small shared
`owned_rows.py` publisher instead copies the cached index,applies only WK's
row to HEAD for the commit,and rebases any staged foreign rows onto that
owned change in the preserved index. It leaves the working document intact.
Six real local-Git controls retain foreign staged/working rows and an unrelated
staged file,and refuse a missing owned row without changing HEAD orindex.
The pagination control first catches differing rename-detection defaults in
cached diff versus diff-tree;both inventories now use explicit no-renames.
Its failed local test isretained,andpost-commit diagnostics run after the
preserved shared index isinstalled,so a diagnostic failure cannot leave it
at the old HEAD. No shared-repository commit was made by that failed control.
[Host controls](../../../archive/experiments/eval/sqlite-cli-agent-20261019/publication-controls.csv)
are0 KVM/compiler calls. This implements the existing ownership rule;it does
not add a repository branch/worktree orcapture another lane's draft result. The same continuation sees two normal batching slots consumed before the owned-row step. A dedicated OS-lifetime publication-owned lock now reserves the next slot while letting scientific writers queue;the normal batch path resumes when that worker releases or exits. The sixth local-Git control and18 existing publication controls pass. [Handoff evidence](../../../archive/experiments/eval/sqlite-cli-agent-20261019/publication-handoff.csv);no KVM/compiler rerun.

U's [October18 optional-input publication/readback](../../../archive/experiments/u-imports/object-writers-20261018/analysis.md)
repeats the source-file race in64fc56dbf:two concurrent PublishedContracts guards
arrived after the measured caller snapshot and were captured by explicit-path
staging. Both guards remain intact and are attributed separately. The exact
committed caller is rebuilt;all122 normal-mode IR/ELF/authority triples match
the measured candidate byte for byte. Sixteen host contract controls pass;
publication-mode KVM is not claimed. The before/measured/committed source
hashes and complete comparison remain raw. Stage compiler changes from HEAD
plus the owned frozen hunk,as for shared documents;an earlier clean diff does
not close the interval before the index reads the worktree.
The [October24 U recovery](../../../archive/experiments/u-imports/guarded-effects-20261024/analysis.md) repeats this with a pending V instruction paragraph. Readback restores that paragraph to its unstaged state without changing its live bytes; a whole-file hash checked stability, not ownership.


The [clocksource-flag prototype publication](../../../archive/experiments/proto/archive/loops/timekeeping-hres-verified-steps/analysis.md)
creates its temporary index with `read-tree HEAD`. The owned commit refreshes
unrelated archived reports before completing; no stop signal or retry occurs.
A later host metadata check confirms the temporary HEAD index has zero file
stat information for a retained report, while the shared index has its cached
949,976-byte size and timestamps. This explains the avoidable refresh, rather
than a compiler or guest delay. Preserve cached information when preparing an
isolated commit index, together with the existing requirement to preserve
foreign staged entries. The small [extract](../../../archive/experiments/proto/archive/loops/timekeeping-hres-verified-steps/git-index.csv)
and compressed `publication-stat-cache.json.gz` retain the diagnostic, including
the initial incorrect literal-size assertion. No timed before/after comparison
or additional execution is claimed.

P's [bit-input publication](../../../archive/experiments/p-asm-files/bit-argument-preservation-20261016/analysis.md)
repeats this on October16: a fresh `read-tree HEAD` private index makes the
owned commit read at least8,818,765,824 bytes before completing. The
[host extract](../../../archive/experiments/p-asm-files/bit-argument-preservation-20261016/git-index-refresh.csv)
retains the sampled process counters and successful publication; foreign
staged entries stay identical. Copy the cached shared index, then remove
foreign staged changes only in that private copy. The cleanup uses explicit
owned paths in the cached shared index. No additional execution or timing
claim follows from this Git diagnostic.

The [October 12 fixed-memory repair/CSV](../../../archive/experiments/sc-static-calls/FIXED-MEMORY-AUTHORITY-20261012.md)
first pushed the kernel using the parent's `main` ref; that ref does not exist
in this submodule. Checking its existing upstream and pushing
`HEAD:refs/heads/ebpfos/v7.1.8` succeeds before the parent gitlink. No branch
is created or switched; the failed push log remains in the raw evidence.

W6’s source-import publication exposed a separate gitlink case in the same
private-index helper. Committing the kernel pointer succeeded, then restoring
the preserved index failed because the helper required a blob entry. A
gitlink has mode `160000` and type `commit`. Apply the already-created commit to
the shared index without touching worktree files, preserve foreign staged
changes, and publish that commit once. The helper now retains either entry
kind; the [real gitlink control](../../../tools/eval/whole_image/test_owned_rows.py)
also retains another staged path and dirty kernel work.

The November 16 register-contract report exposed the corresponding upstream
integration case: the parent pin advanced from fa4c32bac to a7f4337b while the
installed-image checkout remained at 8630c440b. Treating that checkout state as
an unstaged parent edit manufactured a gitlink merge conflict. Upstream
integration now excludes unstaged submodule state from the temporary working
tree and explicitly avoids recursive submodule updates. Staged gitlink edits
still participate in their normal merge. The same existing Git control advances
the incoming pin twice with recursion configured, preserving the old child
checkout, dirty child content, staged/working foreign data and incoming ordinary
files. No clone or project worktree is created by the repair.

A shared main checkout can have another lane’s paths staged or its push in flight. A plain commit after explicit staging can still include pre-existing staged work.

SC's [regular clock check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-REGULAR-20261012.md)
encounters staged U implementation/status changes and uncommitted P prose in
`native-set.md`. A temporary commit index contains only the owned frozen
hunks; while holding the shared index lock, its final index preserves every
foreign entry. The main-branch commit and index comparison are retained in
`results/sc-native-regular-20261012/parent-publication.json.gz`. No branch,
worktree or foreign worktree edit is used.
For new report paths, `update-index --cacheinfo` also needs `--add`; the first
attempt omits it and stops before committing or installing the shared index.
`index-add-retry.json.gz` retains that failure and the correction.

The [ACPI argument prototype](../../../experiments/proto/acpi-argument-local-prefix-boundary/analysis.md)
creates its verified commit in a private index, then fails to restore the
shared index: `os.replace` from `/tmp` to `.git/index` returns `EXDEV`.
The commit exists but the canonical index still has its pre-commit entries.
While holding the shared index lock, a same-filesystem temporary index installs
only the owned committed paths and document hunks, preserving every foreign
entry. `results/proto-acpi-argument-20261013-02/publication.json.gz` records both
attempts. Put replacement index files on the repository filesystem, inspect
HEAD after a post-commit failure, and repair the index rather than creating
a duplicate commit or resetting other lanes' staging.
The October24 V task-boundary step repeats this failure with node-local `/var/tmp` scratch after update-ref succeeds. Its repair writes the prepared index bytes into the owned `.git/modules/kernel/index.lock`, then renames that lock on the same filesystem; the tested commit and concurrent scheduler edits are preserved (`results/v-task-transition-20261024/publication-repair.json`).

V's owner-slot integration collected an older Native-storage assertion before
its concurrent compiler/test update. The old assertion required an empty
compiled list; the newer compiler correctly emitted the unresolved symbol
relocation. Pytest displayed the updated source line while evaluating the older
assertion bytecode. The current focused test passes, and the failed full run is
retained beside its fresh integration retry in the
[lane CSV](../../../archive/experiments/v-linking/l5/results.csv). No storage change was
needed from V. A traceback's displayed current source does not identify the
assertion collected by an earlier worker.

The same integration found a profile object without `.BTF` while concurrent
LIT runs shared `/var/tmp/orgt-lit/Output`. Each run could truncate or replace
another run's `%t` objects between compilation and reading. The default LIT
execution directory is now allocated separately for each invocation. Two
concurrent qualified-reader profile runs pass with separate directories; the
change isolates test artifacts and leaves kernel programs unchanged.

## What happened

SCH's [late-check publication repair/CSV](../../../archive/experiments/sch-file-link/late-null-20261016/analysis.md)
finds a concurrent RT commit had already included its new NULL-pass lines.
Constructing the selected change from that advanced HEAD inserted them twice
in86f5ff778, while the live tested copy still had one.49b0e6bef removes only
the duplicates; both CLIs pass --help and actual KVM counts stay separate.
Before applying an owned patch to a moving HEAD, check whether its hunk has
already landed and compare the resulting staged program with the tested copy.
The raw readback and four committed-count rows retain this failure; no history
rewrite or foreign hunk deletion is used.

P's `80ffda6ea` NULL-formal publication repeats the shared-source race:
`btf_type_pass.cpp` gained another lane's direct-call iterator after P's diff
inspection. The next commit removes only that foreign hunk from the committed
snapshot, leaving its live working-tree edits/header intact. Family controls
exercise the owned headers; the production plugin is rebuilt from the isolated
committed source before any actual caller/image claim. The publication must
stage shared compiler files from HEAD plus owned hunks, just like shared docs.
Evidence: `archive/experiments/p-asm-files/native-null-formals-20261016/analysis.md` and
its compressed host/publication receipts. No foreign work is reset or deleted.

The [IRQ frame repair/CSVs](../../../experiments/p-asm-files/irq-family-20261013.md)
finds P's in-progress matcher hunks included in SC's shared-file commit
`108723b46`. P retains that committed file and SC's count changes, then verifies
a complete snapshot and an isolated control differing only in frame restoration.
`results/p-irq-family-20261013/source-pin.json.gz` records the implementation
pin; the publication adds the owned tests and evidence without a rollback or
another implementation commit. Explicit paths need a final hunk-ownership
review because another lane can edit the same path between checks and commit.

WK's [October 12 shared publication repair/CSV](../../../archive/history/wk-runs/wk-publication-batching-20261012.md)
records six selected-hub commits in one minute despite the retention publisher's
own cooldown. Each scope committed its pending and completed records separately;
independent publishers did not share a phase. One durable selected-path queue
now covers all WK publishers and manual WK timestamps, with a 900-second global
interval outside audited full-run completion. Failed pushes retain their commit
receipt and raw; retry never creates a second commit. 123 host controls include
nine real local-Git cases. The full native-set controller continues unchanged;
no admission gain comes from the publication repair.

RT's [typed static publication](../../../archive/experiments/rt-component-runtime/direct-analysis.md)
in `fa12ef3c5` repeats the shared-document race on October 12. Its pre-staging
diff showed only the RT row in `docs/implementation.md`; the pushed commit
also contains PX2's concurrent byte-width continuation paragraph. The
explicit-path `commit --only` reread the worktree after staging. PX2's text
remains intact; RT's verifier and separate-native KVM results do not validate
that paragraph. `results/rt-direct-link-20261012-07/publication-commit.diff.gz`
retains the exact committed diff. The audit attributes the extra hunk without
rewriting history or another lane's work. The same publication's initial
staged whitespace check stopped on CSV CRLF; normalization to LF preserved
all 83 extracted data rows before the successful commit. The [October19 WK figure](../../../archive/experiments/eval/usefulness-main/RESULTS.md) repeats this with Matplotlib SVG path lines:the untracked export escaped an unstaged diff check,butthe staged check refuses its trailing spaces. The exporter now normalizes line endings/trailing spaces,withall normalized XML attributes/text unchanged;[host readback](../../../archive/experiments/eval/usefulness-main/figure-format.csv) retains the refusal and0 new compiler/KVM calls. The whitespace gate remains enabled.

The [L8 extract](../../../experiments/v-linking/l8/analysis.md) repeats the CSV
line-ending trap after an initial normalization: a still-running writer had
already imported the former CSV default and later appended CRLF rows. The
private-index whitespace check refused publication before any parent commit.
Normalizing after all writers completed preserves the measurements and lets
the same explicit selection publish. The extractor now writes LF explicitly.

WK's [October 11 preparation-cache repair/CSV](../../../archive/history/wk-runs/wk-20261011T210138Z-preparation-context.md) shares `run.py` with an uncommitted SC binding hunk. A retained dry run confirms Git rejects combining `--only` and `--patch`; neither index nor commit changes. The repair tests the exact owned runner source separately, stages its selected hunk, and uses a patch commit with explicit paths while declining the foreign hunk. Before publication, the staged runner bytes must match that tested source and the other staged paths must be the selected repair. Raw diagnostic and publication output are under `results/wk-20261011T210138Z/preparation-context/`. Explicit file paths alone cannot isolate ownership within a shared source file.

On October 11, PX2's [PTE-store publication](../../../experiments/proto/archive/native-abi/pte-preserve-jit/analysis.md)
in `deb34ca88` captured a concurrent V status-row edit alongside its intended
PX2 row in `docs/implementation.md`. An earlier inspection showed only PX2;
the pre-commit check verified paths and whitespace but did not reject the
changed shared-file hunk set. The post-commit diff caught both rows after the
push. They remain preserved, with no history rewrite or removal of V's work;
the publication audit distinguishes V's results from the prototype's 1,024
stores. Raw `results/proto-pte-preserve-jit-20261011-09/publication-commit.diff.gz`
retains the actual shared-table diff. Explicit paths and a prior diff read
still do not isolate hunks when another lane edits the same file in between.

The distinct 2026-10-10 kernel push failure is recorded in
[submodule upstream refs](../../../archive/lessons/submodule-upstream-ref.md).

On 2026-10-10 this lane first observed foreign staged archive paths and `.git/index.lock` while preparing its initial lessons. It waited and committed only its own explicit pathspec in [6e50a83f](https://github.com/eunomia-bpf/ebpfos/commit/6e50a83f). Later push attempts around [e6a07e02](https://github.com/eunomia-bpf/ebpfos/commit/e6a07e02) and [1bfa285e](https://github.com/eunomia-bpf/ebpfos/commit/1bfa285e) returned remote “cannot lock ref … expected …” races; normal push retry succeeded/was up to date. No foreign files were reset, stashed or committed by these steps.

On 2026-10-10, publication of [the fault-store report cleanup](https://github.com/eunomia-bpf/ebpfos/commit/6b35858e) failed twice with `remote unpack failed: index-pack failed`. GitHub reported a missing temporary `objects/ghq_.../pack/pack-...pack` file while writing/renaming the received pack. This differs from a main-ref lock race; the server-side cause is unestablished. Another normal shared-lane push subsequently published the commit: `git merge-base --is-ancestor 6b35858e origin/main` succeeded. No force push, local rollback, credential change or raw-audit deletion was used. A failed individual push does not establish whether a later shared push has published its commit; check the remote-tracking ancestry before declaring publication still blocked.

An earlier dependency race occurred on 2026-09-20: [17befd35](https://github.com/eunomia-bpf/ebpfos/commit/17befd35) reverted five tests committed against another lane’s uncommitted traversal detector. The shared working checkout passed locally while a clean main lacked the function and raised AttributeError. The revert preserved the other lane’s uncommitted implementation. A verified commit must contain its actual test dependencies; seeing them in the shared worktree is not enough. This lesson applies independently of today’s index-lock/push races.

On 2026-10-05 [kernel f69c1b897](https://github.com/eunomia-bpf/ebpfos-linux/commit/f69c1b89772c6ea2167e45b739b81f1e073715f1) removed an unfinished `ebpfos_typed.h` include and `ebpfos_component_is_typed_program()` guard accidentally included when 96a4d35fd staged the shared `component_entry.c`. The referenced header/implementation were absent. The corrected file exactly matched the passing #49 guest source, SHA-256 554ab451a5e5429736b751eae6ad400a31b8e178dd593171c3b1f536830cbbea. The [whole S correctness record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#btf-native-slot-correctness-landing-2026-10-05) retains four-vCPU KVM under `results/s-native-btf-entry-20261005/final-d/` through `final-l/`: 20 positive fixture loads and 862/1,031 signature models, not 862 admissions. The repair recovered the tested source; it did not claim a new run, a timing improvement or BusyBox gain.

On 2026-10-10 the M2 removal/reorder index update waited on `.git/index.lock`, then its explicit-path commit found no remaining changes. Another lane had committed the shared index in [5025c31e2](https://github.com/eunomia-bpf/ebpfos/commit/5025c31e2). The selected entries, including their structured CSV links and retirement status, were present in both HEAD and `origin/main`; the records remain [removal](../../../archive/history/data/m2-remove-migration-round-20261007.tar.gz.md) and [reorder](../../../archive/history/data/m2-reorder-measurement-20261007.tar.gz.md). An empty commit attempt after a lock retry can mean the intended edits were already published by a concurrent commit. Inspect those exact entries before retrying edits or declaring the step blocked. No foreign work was reset or rewritten, and no new execution followed.

On 2026-10-10 at 08:46 UTC, M2’s `git pull --ff-only` reported “fetch updated the current branch head” while WK published [12d94be1c](https://github.com/eunomia-bpf/ebpfos/commit/12d94be1c74ebc5a9b3a84d7367b9df8beac95e5). Its worktree fast-forward from `446432825` then aborted because edited WK report/lesson files and untracked early-gain records would be overwritten. Rechecking found HEAD and `origin/main` already equal to `12d94be1c`; a normal pull retry returned “Already up to date.” The conflicting paths were left untouched. An aborted shared pull need not leave HEAD at its original value or establish that the worktree is synchronized; inspect the refs and affected paths before retrying. Git’s suggested hard reset was not used.

On 2026-10-10 [d532a557f](https://github.com/eunomia-bpf/ebpfos/commit/d532a557f) published M2's two tree-replay retirement entries together with a concurrent data-index refresh. Its diff also contains inventory timestamps, storage changes and new entries from other lanes. M2 verified the [first](../../../archive/history/data/m2-tree-first-inline-replay-20261007.tar.gz.md) and [next](../../../archive/history/data/m2-tree-next-inline-replay-20261007.tar.gz.md) analyses, extract pages and absent raw; that verification does not cover the refresh's other runs. The extra index changes remain preserved. A clean shared path at preflight and `commit --only` do not isolate later foreign hunks in that path; inspect the actual selected-file diff immediately before publication and attribute any concurrent capture honestly. No history rewrite or raw re-extraction followed.

On 2026-10-10 LS's [e04638c33 index publication](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33) included ten concurrently staged SC files and two SC index lines along with its own two shared documentation paths. LS had selected its index hunks and rejected the SC hunk. Its subsequent staged-path assertion failed when the SC paths appeared, but the shell had no failure stop: the following plain `git commit` still ran, including the shared index. The whitespace check also failed on SC's CSV and did not stop that commit. The pushed diff is evidence of publication, not LS validation of the SC source, tests or report. LS preserved the foreign work and recorded the capture rather than rewriting main. [Review and recovery scope](../../../archive/history/2026-10-10-lessons-scalar-and-ownership-followup.md).

## Root cause

On 2026-10-11 U's explicit-path [755436002 integration commit](https://github.com/eunomia-bpf/ebpfos/commit/755436002f5e160e4c130407dff4da98cb5e3691)
captured V's concurrent status-row update in `docs/implementation.md` alongside
the reviewed U row. The earlier diff had two changed lines; the committed
shared-file diff has four. U's compiler/KVM checks do not validate V's enclosing
allocation report. The V row and its owner's subsequent report publication
remain preserved; no shared history or worktree is rewritten. This repeats the
shared-file race above: inspect the actual committed diff as well as the
pre-staging diff, and attribute a concurrent capture before claiming scope.

On 2026-10-10 LS's [39a2d17ad status commit](https://github.com/eunomia-bpf/ebpfos/commit/39a2d17ad)
published a concurrent M2 row alongside its LS row. The shared-file assertion
correctly rejected four changed lines rather than the two owned LS lines,
but its newline-separated shell invocation continued to the explicit-file
commit helper. The M2 text is preserved; its data-maintenance claims were not
verified by LS. Subsequent publication puts ownership checks and the dependent
helper invocation in one checked Python operation: a failed assertion never
calls staging or commit. This repeats the e04638c33 control-flow failure above,
not a new compiler/OS trap or a reason to overwrite another lane's row.

The [SC allocated-tail step](../../../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md)
hit this again: a precheck returned exit 1, but its tool cell continued with
later staging calls. The index then contained eleven SC paths and eight
foreign paths. SC reversed only its index hunk and unstaged only its paths;
the foreign eight were published separately in `efc6267c6`. Subsequent staging
checks handle nonzero return codes before making dependent calls. Raw
`results/sc-allocated-tails-20261010.tar.gz` (`staging-collision.json`) retains
the observed status/counts and the separately committed foreign path list.

On 2026-10-10 [cc7bba40c](https://github.com/eunomia-bpf/ebpfos/commit/cc7bba40c)
captured a concurrent U-row update while committing SC's row in the shared
`docs/implementation.md`. SC's scoped audit does not validate that U-row claim.
Later commits had already followed, so the row was preserved and its attribution
recorded rather than rewriting another lane's history. Explicit paths alone
did not isolate the two edits within this shared file.

The index and remote main ref are shared mutable state. Inference: rechecking status alone does not prevent a race after inspection; committing an explicit pathspec limits which staged changes enter the commit.

U's [narrow GS step/CSV](../../../archive/experiments/u-imports/narrow-gs-xadd-20261012.md)
first pushed its kernel commit to an absent remote `main`, creating that ref.
The kernel checkout actually tracks `ebpfos/v7.1.8`. The same commit was pushed
to the tracked ref, then only the newly created ref was removed with an exact
expected-value lease. The final remote check retains the kernel commit on
the tracked ref and no remote `main`. Parent `main` and the kernel's tracked
ref differ; inspect the submodule's tracking configuration before its push.
The compressed repair record is in `results/u-narrow-gs-xadd-20261012/`.

The e04638c33 recurrence also exposes control flow: printing a failed assertion does not condition later shell commands. A preflight failure must end the dependent commit operation. An explicit commit path excludes foreign files but still takes the current contents of a selected shared file; hunk ownership and file selection are separate concerns. [Observed mixed commit](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33).

On 2026-10-10, LS's [bf7d69f6c assembly/callback lesson batch](https://github.com/eunomia-bpf/ebpfos/commit/bf7d69f6c)
also captured a concurrent index line for `native-record-padding-and-debug-slices.md`
while that target was untracked. The file was subsequently committed by its
owner; LS preserved the index line and checked the target's committed presence.
This repeats the shared-file boundary above: an explicit path isolates files,
not their authors' hunks. Subsequent LS index/status steps select and inspect
only owned hunks before committing. This publication mistake supplied no
compiler or guest result and does not validate the other lane's lesson claims.

The kernel commit explicitly attributes the include/guard to shared-file staging. Inference: staging only an owned filename was insufficient because another lane's incomplete edits occupied the same file; the measured owned build snapshot and the committed file diverged. [Kernel repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/f69c1b89772c6ea2167e45b739b81f1e073715f1).

## Options and trade-offs

Serializing all lanes would reduce races but waste authorized parallel work. Branches/worktrees would isolate indexes but are expressly forbidden here. Explicit-path commits with lock/push retry preserve shared work at modest coordination effort and no Linux/verifier/runtime effect. A genuine divergent remote would require investigation rather than force push; that did not occur in the cited retries.

Staging an entire shared file is convenient but can publish unfinished dependencies unrelated to the verified step. Staging the verified hunks and checking their actual include/call dependencies takes review effort while preserving concurrent work. Removing foreign worktree changes would destroy another lane's implementation; blanket clean-tree gates would stall unrelated diagnostics. The historical repair restored the tested slot rather than completing a separate typed-lease implementation. This is source-publication correctness with no change to Linux semantics or stock verification and no measured performance benefit. [Kernel repair and tested-source scope](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#btf-native-slot-correctness-landing-2026-10-05).

## Decision and rule location

Concurrent explicit-path commits still share an index. This lesson adds no new rule.

The October 5 repair restored the implementation already exercised in the guest. Execution evidence applies to the actual tested source. No new product gate or provenance list is needed. [Historical kernel repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/f69c1b89772c6ea2167e45b739b81f1e073715f1).

## Notice it early

The October 11 [WK optimizer control and CSV](../../../archive/history/wk-runs/wk-opt-split-20261011T005709Z.md)
expose a selected-hunk recurrence. `git commit --patch -- run.py` preserved the
other lane's uncommitted type-recipe lines, but changing their removed line
to patch context moved the optimizer insertion after type lowering in
`d5941d216`. The working file still had the correct order, so its passing
tests did not test that committed recipe. Committed-diff inspection caught
the ordering error before the sole frozen watcher adopted it. Forward fix
`647e9dc4d` restores the measured order without including the foreign type
edit. Actual committed runner/test sources plus the owned order regression
pass 132 host tests and match the entire 49-function measured recipe; no
new compiler/KVM result comes from the snapshot readback. Original and fixed
orders and logs are compressed in the cited raw. Verify the selected commit's
behavior and source dependencies, including command order, rather than assuming
that an edited hunk preserves the passing worktree.

The [packed-result publication/CSVs](../../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md)
repeats the unchecked-command sequence in `d06a1fb36`: Python's CSV writer
emits CRLF, the staged whitespace check fails, and the following explicit-path
commit still runs. Only V paths are captured. The follow-up normalizes its
two CSVs to LF, preserves all measurements, and runs the check separately
before its dependent commit. Raw `results/v-packed-cell-bounds-20261010.tar.gz`
retains the reproduced original whitespace failure; no guest rerun is needed.

P's [narrow-exchange readback/CSV](../../../experiments/p-asm-files/BATCH.md)
repeats this in `2aabd9c57` on October 11: all three CSV lines contain CRLF,
`git diff --cached --check` reports each line, but the unchecked shell sequence
still commits. The forward repair compares all parsed rows with that commit,
normalizes only the endings, and checks whitespace separately before committing.
`git show 2aabd9c57:experiments/p-asm-files/narrow-exchange-readback-20261011.csv`
retains the failing bytes. No compiler/KVM call or measurement changes.

WK's October 11 [preparation scratch analysis and CSV](../../../archive/history/wk-runs/wk-prep-folders-20261011T013000Z.md) repeats that same unchecked CSV publication sequence in `be7a90b95`. The forward repair normalizes 349 rows to LF and independently compares parsed CSV values before checking whitespace separately. Raw `results/wk-prep-folders-20261011T013000Z/cleanup-whitespace-check.log.gz` reproduces the failure; compiler, verifier and timing data are unchanged.

On 2026-10-10, LS's [storage/destination review and CSV](../../../archive/history/2026-10-10-lessons-storage-and-destination-followup.md) caught a bookkeeping recurrence: reading `HEAD` after its commit helper returned recorded [4c9ce0b13](https://github.com/eunomia-bpf/ebpfos/commit/4c9ce0b131f48457b0f632312fefcf295ab09926), the concurrent data commit that directly followed LS's actual [e56eec92f](https://github.com/eunomia-bpf/ebpfos/commit/e56eec92f9fca8285704fa3ae9ac6639f081acb0). Only the uncommitted audit label was wrong; it was corrected before publication. A shared branch tip is not the identity of the commit a command just created. Retain the identity from that commit's output when reporting the step, while checking remote ancestry separately. This adds no product gate or runtime cost.

Recheck status and staged paths immediately before the commit. Retry actual locks; never remove another process’s lock or force a remote update.

Check that a failing preflight actually prevents its dependent staging/commit calls. Use checked subprocess return codes or an explicit shell failure stop; a sequence of newline-separated commands continues after a failure unless told to stop. The earlier SC recovery and LS's e04638c33 capture are host publication failures, with no compiler/verifier/runtime effect.

Inspect the staged diff inside shared files, including new headers and called functions, against the implementation actually tested. An explicit filename and a passing owned snapshot do not establish that every staged hunk was exercised. Preserve unrelated worktree hunks when selecting the verified change. [Observed staging failure](https://github.com/eunomia-bpf/ebpfos-linux/commit/f69c1b89772c6ea2167e45b739b81f1e073715f1).

## Related lessons

V's [varargs preparation publication/CSV](../../../experiments/v-verifier/VARARGS-PREPARATION-20261011.md)
separated its status row from a concurrent PX2 row. A zero-context interactive
commit attempt returned 1; its detailed output was not retained and its cause
is unestablished. The index remained empty. Default-context hunk splitting
then committed only V in `8d5e8288c`, preserving the foreign working row.
Raw `results/v-varargs-order-20261011.tar.gz` retains the initial observation
and the successful interactive output; source and KVM measurements did not change.

[transitional removal](../../../archive/lessons/transitional-removal.md), [duplicate image batches](duplicate-image-batches.md), [archive relocation](../../../archive/lessons/retained-archive-layout.md#archive-relocation).

M2's SC local-storage index updates on 2026-10-10 also exposed a host patch-order constraint. Selected `apply_patch` hunks listed the archive row before the audit and publication rows that precede it in `INDEX.md`. The tool reported “Failed to find expected lines” for the earlier audit row even though an exact readback found that line. Ordering the same selected hunks by current file position applied successfully, preserving all unrelated rows. The [distinct-site analysis/source CSVs](../../../archive/history/data/sc-optimized-local-storage-site-counts-20261009.tar.gz.md) identify the three records being indexed. This is a documentation tool failure and repair, not a compiler or guest result; subsequent publication remained explicit-path and followed successful patch verification.

The [P fault-store record](../../../archive/history/data/p-stores-20261009.tar.gz.md) supplies another 2026-10-10 recurrence. Its analysis and supplemental CSVs were already pushed (`7080cb8e3`), but a concurrent inventory rewrite replaced the selected extract-link rows before explicit-path publication `1471eda6b`. That commit captured the concurrent refresh's bookkeeping hunks and omitted the intended P rows; remote ancestry alone did not establish publication of those links. The live row readback caught the omission. `e5c5b8656` restores only the selected archive's two index/inventory rows, retaining the other lane's entries and historical data. The repair compares those files against the expected named-row change immediately before committing and checks the published row contents afterward; this addresses the observed shared-file race without a product gate or compiler/guest rerun.

U's [October 11 GS arithmetic extract](../../../archive/experiments/u-imports/percpu-arithmetic-20261011.md)
recurs on default CSV CRLF: the staged whitespace check stopped the dependent
commit. All five extracts were normalized to LF; parsed values are unchanged.
The reproduced failed check is compressed under
`results/u-percpu-arithmetic-20261011/final-source/csv-crlf-check.log.gz`.

P's [completed WK assembly extract](../../../experiments/p-asm-files/wk-core-load-115921-20261011.md)
repeats the CSV issue: the unstaged whitespace check catches Python's default
CRLF before publication. Both retained readers now request LF explicitly;
all 75 parsed rows survive normalization. The failed check, pre-normalization
CSV and equality record remain in `results/p-wk-core-load-115921-20261011.tar.gz`.
This changes no compiler or KVM verdict.

P's [locked-XOR publication/CSVs](../../../experiments/p-asm-files/locked-xor-20261011.md)
exposed a submodule push-target recurrence: using the parent's `HEAD:main`
created a new remote kernel branch rather than advancing its configured
`ebpfos/v7.1.8` upstream. The owned commit was pushed to that upstream before
the parent gitlink; the extra branch was removed after checking it still named
only that owned commit. Raw `publication-correction.json` records the commands
and final remote ref. A shared parent and pinned kernel need their own push
ref checks; this correction changes no measured compiler or guest result.

## Already captured staged paths, 2026-10-11

RT's October 12 [drain scan](../../../archive/experiments/rt-component-runtime/drain-analysis.md)
publishes its thirteen code/evidence paths separately in `3231c4e19`. Its
shared plan-row patch attempt stages nothing; V's concurrent `cb32a35c1`
captures the RT row before the retry. Exact committed-row readback confirms
the 69 cases / 352 snapshots / 138 source calls and their open integration
scope. The empty retry is not a missing runtime commit or a reason to rewrite
the shared plan. RT attributes that row without claiming V's buffer evidence.
Raw `results/rt-drain-scan-20261012-01/publication-plan-commit.diff.gz` and
`publication-plan.log.gz` retain the captured diff and empty retry.

V staged nine explicit paths for the [saved-address ABI step](../../../experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md).
Concurrent U commit `e92b14b6a` captured them alongside its three fixture paths;
V's subsequent `commit --only` returned 1 with no remaining changes. Exact
source/analysis/CSV readback established publication before raw cleanup,
without rewriting the mixed commit or claiming validation of U's fixture.
The CSV had also retained Python's default CRLF endings: an earlier check
omitted the then-untracked CSV. The forward fix preserves every parsed
measurement row and checks the selected CSV explicitly before publication.

### A whitespace refusal must stop publication

The [SC pointer-freeze repair/CSV](../../../archive/experiments/sc-static-calls/POINTER-FREEZES-20261011.md)
repeats the CSV boundary: default Python CSV output used CRLF and the staged
whitespace check refused it. The checked Python sequence stopped before
commit/push; LF extraction then passed. Foreign staged paths were preserved,
and the commit selected only SC’s explicit paths. Raw
`results/sc-pointer-freeze-20261011.tar.gz` retains the first CSV and refusal.


The [U pair-progress analysis/CSV](../../../archive/experiments/u-imports/scalar-pair-progress-20261011.md)
repeats the same guarded publication sequence: the then-untracked CSV used
Python's default CRLF, so the staged whitespace check stopped before commit.
LF extraction preserves all **4,552** parsed records; only the two repaired
publication paths are restaged after checking the existing explicit index.
Raw `results/u-pair-progress-20261011/publication-crlf.csv.gz` and
`publication-whitespace-refusal.log.gz` retain the original extract and refusal.

The [RDMSR step/CSV](../../../experiments/p-asm-files/rdmsr-unchecked-20261011.md)
repeats the failure-stop trap: an unparenthesized multiline runner assertion
fails `py_compile`, but the enclosing shell continues into publication
`84dc44052`. A forward fix preserves the actual KVM evidence, passes parsing
and executes the exact warning assertion on both saved logs. Raw failure and
correction checks remain under `results/p-rdmsr-unchecked-20261011/`.

On October 12, the [strncasecmp prototype](../../../archive/experiments/proto/archive/loops/strncasecmp-verified-steps/analysis.md)
ownership check stopped before staging when U added a second implementation-plan
hunk. The prototype staged its own hunk, then declined U's remaining hunk in
an explicit-path patch commit. The audited `cd38a80cc` contains only the
prototype's twelve paths and plan paragraph; U's work stayed in the checkout.
Raw `results/proto-strncasecmp-verified-steps-20261012-01/publication.json.gz`
and `publication-commit.diff.gz` retain the refusal summary and committed scope.

The [October 12 scoped receipt/publication recovery/CSV](../../../archive/history/wk-runs/wk-20261011T235356Z-hub-receipt-recovery.md) retains another actual remote `cannot lock ref` race. The scoped publisher had retried index locks only; it now retries this existing shared-push race with a bounded count and retains raw after any final failure. Its host control simulates rejection then success without a real push. The first fixture omitted the repository history directory and is preserved before the corrected 47-test run. No reset, stash, force push or foreign staging is used.

The [later hub publication repair/CSV](../../../archive/history/wk-runs/wk-20261012T082200Z-hub-publication-race.md) records the less specific `remote rejected main -> main (failed)` form. Exact analysis/CSV bytes were already present at `origin/main` after another shared push; the failed publisher unnecessarily retained raw and requeued the scope. On a rejected push, recognize that existing successful publication only after exact evidence readback; mismatching or missing remote data still fails and preserves raw. The first host control catches a loop-break error that still reaches the failure guard; the corrected 23-test suite covers both matching and mismatching remote data. No compiler/verifier verdict changes.

The [October 12 WK image-tree retention record/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-kernel-build-retention.md) retains another shared-document recurrence: `7a6866abe` included PX2’s continuation-cell hunk alongside WK’s disk-policy change in `docs/implementation.md`. A script printed the diff and continued to commit without a separate ownership decision. The foreign text is preserved and the compressed actual diff identifies both owners; WK claims no prototype execution. Inspect the hunk set before a dependent commit, and isolate the owned hunk when a shared document has foreign changes.

The [protected-CALL DF step/CSV](../../../experiments/p-asm-files/protected-call-df-20261012.md)
stopped before staging when the shared plan also contained a prototype hunk.
P withdrew only its own row addition and published eight independent paths
in `d856fa2f8`; the foreign edit remained and its owner published it separately.
The later clean-plan update selects only P's row. Raw `publication.json` and
`publication-plan.json` retain the refusal and selected scope; no foreign
staging or worktree rewrite followed.

SC's [completed-WK readback/CSVs](../../../archive/experiments/sc-static-calls/WK-032234-READBACK-20261012.md)
hit the same guard when another lane added an implementation-plan hunk after
SC recorded its owned hash. The assertion stopped before staging. Concurrent
U commit `49171034c` then included SC's row too; the attempted withdrawal
stopped when that row was already committed. SC preserved it and excluded the
plan from its own commit. Raw `ownership-failure.txt.gz` and the concurrent
commit diff retain the refusal and attribution; no foreign edit was overwritten.

The [October 12 copy-count scope/CSV](../../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) finds another lane’s staged paths in the shared index. V incorrectly asserted that the whole index contained only its four report paths; the shell then continued after that assertion failed. The explicit-path commit `6b2eb2eff` nevertheless contains exactly those four paths and only V’s plan row. The committed-scope audit is retained in `results/v-unsigned-result-20261012/shared-index-check.json.gz`. Check the selected path set rather than clearing foreign staging, and keep a failed check and its dependent mutation in fail-fast execution.

The [WK comparison publication correction/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-hub-comparison-context.md) records another missed dependent stop: a concurrent scoped publication changes the board, and the Python stale-board assertion preserves its newer rows, but a shell `set -e` placed after Python still permits the partial commit. Put the failure guard before the verifying command. Preserve the newer board and finish the omitted footer/lesson updates in the correction, rather than overwriting another completed measurement. The tested reporting code remains valid; the incident supplies no compiler or verifier verdict.

The [copy-register follow-up/CSV](../../../experiments/v-verifier/REGISTER-COPY-20261012.md) records concurrent `5edbfcd28` committing V’s shared decoder hook before V’s new header. Reapplying the owned delta to the advanced HEAD staged a duplicate include and block. The cached-diff inspection stopped the dependent commit; only that duplicate cached delta was reversed, with the live decoder preserved. V then committed the missing verified header, tests and evidence. `results/v-copy-roles-20261012/runtime-sites.tar.gz` retains the initial staged diff and concurrent commit identity. Compare the current HEAD before reapplying shared hunks; already committed owned code is not another pending change.

The [copy-nullability scope/CSV](../../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) correctly stages only V’s row, then `git commit -- <paths>` reloads the shared document from the worktree and includes U’s unstaged row. The unpublished commit is corrected by reversing only U’s index delta and amending from the verified index, leaving U’s worktree edit intact. An explicit commit pathspec does not preserve partial staging; use the inspected index for shared-file hunks and verify the resulting commit before pushing. `publication-readback.json.gz` retains both actual commit diffs and the restored unstaged U row. The same pathspec reread recurred during the [October 15 native-global publication/CSV](../../../experiments/v-verifier/NATIVE-GLOBAL-OBJECTS-20261015.md): unpushed `cd66e383e` included RT’s live row; corrected `4b5072945` commits only V’s row and preserves RT’s edit in the worktree. `results/v-native-global-objects-20261015/publication-readback.json.gz` and the two compressed diffs retain the correction before push.

The [hardware-boundary selection/CSV](../../../archive/history/wk-runs/wk-native-boundary-selection-20261012.md) stops a partial shared-file patch before staging: the local variable still holds STATUS rather than the native-set document. The assertion protects the pending SC contract paragraph. Read the intended shared document explicitly when building its owned index delta; the repaired patch contains WK’s Entries only and leaves SC’s worktree paragraph untouched.

The [native-window publication/CSVs](../../../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md)
again stops on default CSV CRLF at the staged check. Normalizing both extracts
preserves every parsed value; the differential writer now requests LF.
`results/sc-native-user-window-20261012/first-parent-staged-check.log.gz`
retains the failed check, whose dependent commit did not run.

The [WK scoped-board refresh/CSV](../../../archive/history/wk-runs/wk-hub-scope-refresh-20261013.md)
recurs on a new extract: the unstaged diff check omits its untracked CSV,
then the batched publisher rejects CRLF at the staged check. Normalize LF
without changing parsed cells and re-submit the same publication phase.
Its compressed original CSV and actual rejection remain beside the analysis.

The [October15 RT entry readback and hash CSV](../../../archive/history/wk-runs/wk-runtime-progress-20261015/entry-final-readback.md) repeats this with byte-exact copies of RT's published CRLF tables. The staged check stops the dependent WK commit. Keep the byte-exact originals compressed, normalize only the derived committed copies to LF, assert parsed-cell equality and record both hashes before resubmitting the same phase. The actual refusal and original reader/receipt remain under `results/wk-20261015T143402Z/rt-entry-final-readback/`; no primary RT data or foreign staging is changed.

The [regular clock check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-CLOCK-20261012.md)
finds six P paths staged before SC staging; its ownership assertion stops both
staging and the dependent commit. Their publication clears the index before
SC retries, without changing foreign work. Raw refusal:
`results/sc-native-clock-20261012/publication-index-refusal.json.gz`.

The [original-inline CR4 check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
stops its publication hash check after V adds container-typing hunks to the
shared type pass. SC stages its exact tested frozen file into the index,
without rewriting the live file; the foreign hunks remain uncommitted.
`results/sc-native-inline-cr4-20261012/publication-owner-refusal.json.gz`
retains both hashes and the foreign diff. Explicit paths alone would have
included untested code and its still-uncommitted header.

The [void-boundary check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
finds a concurrent safe-MSR addition in the native list and native-set document.
Stage the verified IRQ-only snapshot, preserving those live hunks. The first
content guard stops staging; a subsequent empty-index commit attempt creates
no commit. `results/sc-native-void-20261012/kernel-stage.json.gz` retains the
correction, and final commit guards use fail-fast execution.

## Shared hook captured before its header, 2026-10-13

The [native-call declaration repair/CSV](../../../experiments/p-asm-files/native-call-declarations-20261013.md)
records `f90f92f86` including P's in-progress shared-file hooks while
`call_declarations.h` was untracked. Reapplying those hooks to that committed
snapshot first duplicated a local variable. Preserve the committed file and
V's changes, deduplicate the private snapshot and verify both complete compiler
arms before publishing the missing header/tests. `publication-gap.json.gz`
under `results/p-native-call-declarations-20261013/` retains the commit, three
hooks and missing-header lookup. No shared rollback or lost hunk is used.

## SC array CSV recurrence, 2026-10-14

The [array storage report/CSV](../../../archive/experiments/sc-static-calls/ARRAY-STORAGE-20261014.md)
repeats default CSV CRLF. The guarded staging check stops before committing;
LF normalization preserves all 196 parsed rows. The subsequent commit preserves
foreign index entries and implementation rows. The reproduced refusal and parsed
row comparison remain as `csv-whitespace-reproduction.log.gz` and
`csv-whitespace.json.gz` in `results/sc-array-storage-20261014/`.

The [erased-producer group report/CSV](../../../archive/experiments/sc-static-calls/ERASED-PRODUCERS-20261014.md)
repeats this boundary: staging rejects CRLF before commit. The following
receipt lookup also stops before any push. Explicit LF preserves all 2,129
parsed data records; the corrected explicit-path commit is pushed.
`results/sc-erased-producers-20261014/publication-check-repair.json.gz`
retains the comparison. The producer/admission data are unchanged. The [October17 native-entry publication check](../../../archive/experiments/p-asm-files/native-entry-coalesce-20261017/publication.csv) reproduces the same default-CSV CRLF refusal; LF keeps the parsed cells and executable products unchanged. The guarded check stopped the first dependent commit, and the corrected explicit-path publication succeeded.

## Result retirement receipts cover a narrower scope, 2026-10-14

WK's [result readback/CSV](../../../archive/history/wk-runs/wk-result-retirement-receipt-scope-20261014.md)
first compares ten retirement-evidence paths to the eleven-file shared commit
and fails: STATUS belongs to the publication phase, while retirement waits on
the result analysis and CSVs. A second lookup uses the counts-table label
`exact_cache_receipts`; the audit JSON declares `exact_receipts`. Read each
record's declared scope and field names before comparing it. The corrected
readback verifies all eleven pushed files, 776 exact receipts/physical objects
and unchanged flags for all 1,012 roots. Failed assumptions and actual schemas
remain in `results/wk-busybox-open-scope-20261014T181433Z/readback-schema.json.gz`.
Production code and measured admission flags are unchanged; no new compiler
or KVM call follows from this host diagnostic.

WK's [generic RT extraction](../../../archive/history/wk-runs/wk-runtime-progress-20261015/analysis.md) repeated the same CRLF boundary on October15: copying the upstream CSV bytes kept carriage returns, and the batched staged check stopped before commit. Normalizing the four `generic-*.csv` extracts to LF preserved every parsed cell; guarded publication then pushed `ba37b2996`. This is a report-format repair, with no new execution or changed timing values.


SC's [reference ABI analysis/CSVs](../../../archive/experiments/sc-static-calls/SCHEDULER-REFERENCE-ABI-20261015.md)
repeats the CSV boundary: default CRLF stops the guarded staged check before
commit. The retained extractor now requests LF; parsed cells remain identical.
Raw `results/sc-reference-finalize-20261015/publication-preflight-crlf.json.gz`
and `csv-format-diagnostic.json.gz` retain the refusal. Foreign staging stays.

The native-provider follow-up (`results/p-native-provider-merge-20261015/typed-publication-failure.json.gz`) hit an outdated ownership assertion: its expected list included unchanged report files. The private-index guard created no commit and preserved the shared index/work. A shell wrapper nevertheless attempted the dependent push (reported “Everything up-to-date”) and then failed to read the absent commit receipt. The retry compares actual changed path hashes and runs publication, receipt checks and push sequentially with checked subprocess return codes. No source or measurement gain is assigned to that failed publication.

The [RT267 publication](../../../experiments/rt-live/ready267-analysis.md) stops before a commit when EV has an uncommitted replacement of the STATUS block. The first progress edit had already changed RT's implementation prefix, so replaying the whole edit would duplicate it. Retain that owned prefix, transform only counts/evidence separately on HEAD and the working draft, and publish the HEAD-derived hunk in a private index; EV's draft/classification remains unstaged. No guest, compiler or timing result belongs to this host documentation stop.

The [RT export-resolution preparation](../../../experiments/rt-live/export-symbol-analysis.md) repeats the dependent-command error: a host DATASEC-offset assertion fails, but a following shell newline launches the rebase. Interrupt that rebase and retain its partial logs, then complete the corrected storage/ABI comparison before rerunning. No KVM executes before that comparison. Run fallible prerequisites and their dependents in separately checked calls or checked subprocesses; a later successful compiler exit does not erase the earlier stop.


The [fixed-object publication/CSVs](../../../archive/experiments/p-asm-files/native-object-formals-20261016/analysis.md) stopped before committing because Python csv.DictWriter default CRLF rows fail git diff --check as trailing whitespace. Emit LF explicitly and normalize only the owned extracts; retain the same private-index path/hunk isolation on retry. No foreign index entries or worktree contents were changed.


The [October17 source-context publication/CSVs](../../../archive/experiments/p-asm-files/native-context-contracts-20261017/analysis.md) commits successfully but another lane advances HEAD before the publisher compares cached raw diffs. Those diffs are relative to HEAD,so they cannot establish preservation across a concurrent commit. The publisher stops before replacing the live index. Reconcile only the30 owned paths from the committed tree and compare unrelated index entries by their stored mode/blob/stage,not a changing HEAD-relative diff;foreign entries remain exact. The verified commit is pushed before raw retirement. Future publication uses a compare-and-swap HEAD update and retries against the new committed tree rather than overwriting concurrent work.

WK's [calibration-reuse result](../../../archive/experiments/eval/agent-evolution/task-agent-reuse/analysis.md) published `5263e314a` with a suffix-filtered explicit path list containing Python/CSV/Markdown but omitting the new `controller.cpp`. The final git-status check exposed that untracked owned source. `edd899e73` pushes its exact bytes,checked against the executed source archive,before any build/raw retirement. Explicit staging avoids foreign files but does not establish that every new implementation file was selected;the committed source and analysis must both be reviewable. No new KVM result is assigned to that publication repair.


The [identical-input task-entry study](../../../archive/experiments/eval/agent-evolution/task-entry-identical/analysis.md) repeats the fresh-index stat-cache trap: a `read-tree HEAD` private publication waits in `folio_wait_bit_common` and is stopped before changing HEAD. A [metadata-only replay](../../../archive/experiments/eval/agent-evolution/task-entry-identical/publication-index.csv) shows cached size zero for the fresh index and a populated size for the shared index on the same tracked report. Copy the cached index and hold the shared index lock while isolating the owned lesson paragraph;the corrected publication preserves the other lane's dirty lesson hunks. Raw diagnostics live under `results/wk-task-entry-identical-20261017T112311Z/`;this adds no KVM or workload-timing credit.

The [cold-inclusive horizon cleanup](../../../archive/experiments/eval/agent-evolution/task-agent-cold-horizon/analysis.md) repeated a dependent-command error on October17:the completed reader returned a KeyError,but the same orchestration cell still launched publication. Cleanup commit1a9901f44 therefore briefly published the base reader’s intermediate analysis. The correct result commitdfd3669ff and raw were intact. Stop on the prerequisite’s actual exit code before invoking its dependent publisher,then regenerate the entire final analysis and compare all prior result CSVs to the verified result commit. The base reader also needed to accept the actual retained-study retirement field rather than hardcode the previous transport study. Raw post-retirement-initial-failure.json.gz and reader-repair.csv record the error and correction;no new KVM or changed measurement follows.

The [October17 strict scheduler publication recovery](../../../experiments/wk-whole-kernel/scheduler-bulk-bindings/publication-lock-recovery.csv) retains an empty index lock after more than two minutes of retries,with no live Git process or open-file owner. Its exact empty bytes,inode and timestamp are saved before removing the abandoned file;the shared index and foreign work are not reset or overwritten. The preceding host readback expected only two whitespace corrections but also encountered four valid dependency-label enrichments. A shell had started the dependent publisher after that assertion;it is stopped before committing,and the corrected827-original check plus unchanged raw/result/audit hashes are published. The orphan's exact process-level origin is unestablished. No active process's lock is removed,and no compiler/KVM rerun follows this publication recovery.


WK's [single-headline publication/CSV](../../../archive/history/wk-runs/wk-single-headline-20261018.md) catches a host-only self-wait:the selected-blob publisher owns .git/index.lock,then calls publication.git for rev-parse;that helper waits for every index lock,including its caller's. Interrupting the owned PID runs its finally block and releases only its own lock before any Git mutation. Use a direct read-only Git query inside a deliberately held shared-index critical section;keep private-index mutations separate. The initial script/diagnostic remain compressed in results/wk-open-image-20261017T055349Z/single-headline-initial-*.gz. No KVM call or verdict changes.


## Per-batch publishers bypassed the shared interval, 2026-10-18

WK classification, coverage, frontier and whole-image reports called direct commit helpers even though a central batching service existed. Updating that service alone therefore could not stop the history flood. The [repair and host controls](../../../archive/history/wk-runs/wk-publication-throttle-20261018/analysis.md) route every WK publisher through one durable30-minute interval,remove the completed-run exception,and replace the helper used by the already-loaded controller. Restart the reporting watchers so they adopt the changed imports;preserve the active compiler/cache processes. A411-update temporary-Git regression produces no mutation before the deadline and one combined commit at1800 seconds;push retries reuse that commit. Local report refresh and admission measurement continue throughout. Explicit paths protect the other lanes' staging,but do not limit commit frequency.


The [named measurement integration](../../../experiments/eval/named-measure/analysis.md) finds concurrent RT named-client additions inentry_build.py after WK added its measurement helper. Explicit-path publication would include foreign hunks. WK removes that shared file fromits pending queue,moves only its owned helper tofunction_measure_build.py,andpreserves RT's live work. A fresh host rebuild isbyte-identical to the executed measurement client;the actual old recipe remains archived. Neither the shared index nor foreign work isreset.

The same step's batched staged check then refuses an extra EOF blank line inthe newly relocated helper. A worktree diff before staging didnot inspect that then-untracked file. The actual refusal and[small extract](../../../experiments/eval/named-measure/publication-check.csv) retain the stop before commit. Normalize the owned final newline andresubmit the same batch;foreign staging andall executed bytes remain unchanged.

WK's same result readback then compares the just-pushed analysis withthe live file after its cleanup worker has appended a retirement receipt. That host assertion fails even though the result commit isalready inorigin/main. Compare unchanged result CSVs against the result commit andcheck cleanup additions separately;the [post-retirement readback](../../../experiments/eval/named-measure/cleanup-readback.csv) confirms61,583,360 allocated bytes removed and35/18 table replays,withno new KVM. Rawpost-push-readback-scope.json.gz retains the failed expectation andcorrection.


The October18 publication refusal also killed the frozen census atbatch222 because submit propagated a Git check error. [Kernel-call measurement host checks](../../../archive/experiments/eval/kernel-call-costs/host-checks.csv) retain10publisher/2resume controls. Submit now records a local error andleaves exact paths queued;publication failures do not stop compilation/KVM. The frozen e98 census resumes223audited batches/14,272roots andfirst advances to14,336without repeating those completed loads. Raw `results/wk-open-image-20261018T032107Z/resume-identity.json.gz` retains its previous executable hashes;compiler andcanonical inputs stay fixed. The same kernel-call reader also corrects the older host reader's relative raw-path symlink by resolving the path;five copied-receipt controls pass withzero new KVM calls.

The same October18 step catches CRLF trailing whitespace in three newly written kernel-call metadata CSVs before committing. The [publication check](../../../archive/experiments/eval/kernel-call-costs/publication-check.csv) retains the refusal andLF correction;unlike the earlier failure,the resumed census continues. Python CSV writers for repository extracts mustuse the established LF writer.

The October18 [runtime measurement publication](../../../experiments/eval/framework-measurement/publication-readback.csv) refuses a stale sharedTODO digest after P advances HEAD. The only uncommitted difference isWK's own row;reconstructing current HEAD plus that row equals the live file exactly. Resubmitting the reviewed file preserves the already committed P updates andselects no foreign uncommitted hunk. Source andKVM data areunchanged.


## RT hunk deletion recurrence (2026-10-18)

The [file/pipe publication](../../../experiments/rt-live/file-arrivals-analysis.md)
keeps foreign source cleanup out of its commit, but its hunk helper treats
`new in body` as an already-applied edit. An empty replacement always passes
that test; a replacement containing only an existing context line does too.
The intended helper removal is skipped in `0698c9d66`, and the first follow-up
`4af8d0f09` has no tree change. `aba5c5faa` uses adjoining context to remove the
identical duplicate. The resulting committed source matches the retained
working source after excluding the preserved foreign cleanup hunk. Verify the
actual resulting tree against the intended edit before publishing; substring
presence alone cannot establish that a deletion applied. No new KVM claim or
change to the recorded admission/link results follows from this correction.


The [completed-census publisher controls](../../../archive/history/wk-runs/wk-final-20261018T115713Z/publication-controls.csv) catch another mutation flood after a quiet interval:two unchanged submissions one second apart perform add/push twice,even though neither creates a commit. The no-change branch cleared the queue without updating the interval timestamp. It now records the completed flush time,so the next tick performs no Git mutation. All11 temporary-repository controls pass;actual before/after outputs are compressed as `publication-noop-{before,after}.json.gz` under `results/wk-open-image-20261018T032107Z/`. The four reporting processes reload under their publication lock to adopt the changed imports;the compiler supervisor andcache collector stay untouched. This is additional index/push rate control,not a new execution or verifier result.

The [resident-cost publication extract](../../../archive/experiments/eval/framework-task-resident-cost/csv-publication.csv)
repeats default CSV CRLF at the12:49 guarded WK publication. Eight manually
written metadata CSVs fail staged whitespace checking before a commit.
The real refusal remains visible;an isolated no-index reproduction preserves
CRLF bytes andasserts parsed-cell equality after LF normalization in
`results/wk-framework-task-resident-cost-20261018T123622Z/csv-newline-control.json.gz`.
Both new preparation writers request LF explicitly. Measurement artifacts,
verdicts andtimings are unchanged;the corrected phase publishes as95767e275.
This supplemental diagnostic receipt follows in the next shared phase.
A worktree-only check before staging had omitted these new untracked CSVs.

The [WK retirement phase](../../../archive/history/wk-runs/wk-results-retirement-20261018T1305Z/analysis.md) exposes a host-only publication-waiter race after `d3b5ac3af` is pushed by the normal service. A one-off helper wakes for the old deadline, then recomputes a new30-minute deadline while holding the WK phase lock, even though that phase has already been drained. The helper is stopped (exit143), and the lock is successfully reacquired; [receipt](../../../archive/history/wk-runs/wk-results-retirement-20261018T1305Z/publication-waiter-race.csv) records the actual process and diagnostic, with no new KVM or git commit. Reuse the existing deferred publisher, which returns during cooldown; a one-off waiter must never sleep for a new interval inside the shared phase lock. The executed helper remains compressed in the cited raw audit for inspection and is not restarted. The [October26 completed-option publication recovery/CSV](../../../archive/experiments/wk/wk-scope-verifier-intake-20261026/publication-recovery.csv) repeats the waiter failure after an active Git index lock interrupts the saved commit push path: commit c4968d556b is already pushed and its queue drained, but the one-off retry reserves another interval. Exact owned-report and WK-row readback reconcile that existing commit, and only the waiting publisher is stopped; no extra commit or compiler/KVM call follows. A retry after commit must stay in push/readback recovery for that same owned step rather than re-entering commit reservation. Shared-document remote readback compares the owned row, preserving later foreign rows.

The same WK follow-up replaces the one-off note waiter with optional durable notes in the existing publication queue. Notes accumulate during cooldown,enter the same selected-path phase commit,andclear only with that phase's successful push;there is no new waiting path. Thirteen publisher controls include two notes sharing one commit and note-only submission staying pending. The four metadata publishers are restarted with the updated module;the census supervisor andKVM work are untouched. [Restart/host controls](../../../archive/experiments/eval/framework-task-resident-evolution/analysis.md).


October19 [retirement manifest pagination](../../../archive/experiments/p-asm-files/value-imports-20261019/analysis.md) finds that the cleanup publisher selected retained-0*.csv and omitted retained-10.csv. Its743 rows match six surviving artifacts and737 hashes in the later pushed retirement extract. Select every generated manifest part and compare the complete part inventory before committing;an explicit-path commit still omits evidence if its inventory filter is incomplete. No new compiler/KVM run is claimed.


The [October19 numeric-entry publication/readback](../../../archive/experiments/v-verifier/ENTRY-ADDRESS-DOMAINS-20261019/analysis.md) catches the same race before committing:a copied register_entry.cpp also contains P’s pending packet-slot fallback. Keep that first snapshot uncredited as a causal comparison,rebuild from frozen63570e2a7 plus only the owned audit hunk,and stage shared C++ consumers as HEAD plus those exact lines. After P independently lands its hunk,the combined measured snapshot matches current HEAD plus the owned change;all200 preparation verdicts andboth offered ELF/authority pairs agree with the isolated control. The owned header/test andall shared source readbacks remain explicit;no foreign working hunk is removed.

The [October19 scheduler join refresh](../../../archive/experiments/wk-whole-kernel/open-image/wk-open-image-20261019T194106Z/scheduler-current-gap/analysis.md) repeats the flat-to-paginated table transition in a reader:the current delta has no functions.csv andtwo existing numbered parts. Use the common table_rows reader instead of retaining the flat filename. [The actual part/row readback](../../../archive/experiments/wk-whole-kernel/open-image/wk-open-image-20261019T194106Z/scheduler-current-gap/pagination-readback.csv) preserves all827 scheduler names andaccounts forRT’s new PELT link (compiled gap369→368,complete admitted gap77→76);source admission counts stay641/336/336. The missing flat path was observed before refresh;no missing-file exception ornew compiler/KVM execution isclaimed.

The [October19 scan-heavy SQLite publication recovery](../../../archive/experiments/eval/sqlite-scan-heavy-agent-20261019/publication-recovery.csv) records a real Git patch refusal after all22 scientific tables replayed:the generated shared RESULTS block added a blank line at EOF. Normalize transformed documents to one final newline andinclude real base/new blob IDs in standard Git patches,so --3way can use its actual base instead of falling back from a missing-blob diagnostic. The compressed original failure stays under the study raw root;standard Git applies/checks the repaired patches in a disposable private index before waiting forpublication. No guest,price,gate,horizon orfixed study-clock snapshot isrepeated orchanged.

The [V private-import run/CSV](../../../archive/experiments/v-linking/private-native-imports-20261024/analysis.md) catches another staging race: f9f9332105 captured two concurrent native-alias lines before their header was committed, and a tracked-only build demonstrates the missing dependency. Owner commit dcda2b1339 supplies the header before a corrective source commit publishes, so the repair stops and preserves the completed feature. Freeze the owned patch at edit time; a later whole-file read can include unrelated work.

On 2026-10-24, a three-way patch for WK’s two PoC rows conflicted after RT committed a neighbouring row. Select each owned row directly: the publisher now accepts multiple prefix/row pairs per file. Ten local Git controls preserve adjacent foreign rows independently in HEAD, the staged index and the working file. The [census/CSV](../../../experiments/wk-whole-kernel/link-census/20261024T075946Z/analysis.md) retains the verified step; no shared file or index was overwritten during recovery.

The [October25 RT entry-effects trial/CSV](../../../archive/experiments/rt-linking/entry-effects-20261025/analysis.md) catches a context-free staging error before commit: selecting an insertion-only hunk from a diff containing foreign additions placed that insertion at the newer working-file line number in the index. The exact staged reader failed to compile. Reconstruct the staged file from HEAD plus the owned transformations, preserve the foreign working file, and compile the staged source with its staged headers. The corrected build passes19 controls, preserves589 fixtures and reproduces every source effect consumed by the two KVM boots. Inspect indexed insertion locations; explicit path/hunk selection alone does not establish the tested source.

The [October25 WK replay/CSV](../../../experiments/wk-change-study/analysis.md) also found verified publication postponed by a foreign documentation row: the selected WK row was unchanged, but the whole-file digest changed. Validate each declared owned row and retain full-content checks for code/results. Thirty-nine local controls preserve foreign working and staged edits. They also reproduce Git’s capitalized “Your index contains uncommitted changes” refusal; normalize its case before the existing checked fast-forward fallback, retaining the required pull/rebase attempt and upstream ancestry check. No scientific run is repeated for this publication repair.

The [October27 parallel census measurement](../../../archive/experiments/wk/wk-parallel-loads-20261027/analysis.md) repeats the CSV line-ending trap: a copied 44-stop raw table retains CRLF, so the selected-index whitespace check stops before a commit. Normalize the report copy to LF and compare all 44 decoded records unchanged; retain the original raw CSV and failed check. The corrected publication changes no measured outcome, compiler or KVM run.

FORMAL's in-place instance push encountered independent coordinator instruction
commits on remote main while its source commit was local. A dirty shared
checkout could not rebase. The committed trees merged cleanly; a two-parent
main commit integrated both histories through a private index. For the
append-only instruction document, the missing incoming committed text was
appended to the live file rather than replacing another lane's pending W4
paragraph. The index incorporated the incoming committed text while retaining
foreign staged state. No branch, worktree, stash, reset or foreign text removal
was needed. The completed instance analysis records both parents' context. A later
coordinator change also updated clean design files and the shared schedule;
the committed trees merged independently of pending working rows. Incoming
design text was integrated, pending schedule rows were retained by their keys,
and two independent instruction additions were concatenated only after the
three-way conflict showed an empty base block. An incoming side that is exactly
an appended suffix can also join pending text when its previous final paragraph
was edited; retain that pending paragraph and append only the incoming suffix.
No pending text was selected
for the committed merge or removed from the working document.

AOTINIT's [boot PoC](../../../experiments/aot/a3c/analysis.md) also finds shared
checkout test races: xdist workers discover different files or methods while
other lanes add tests, and loaded assertions can outlive a test-file edit.
Passing every file explicitly repeatedly scans shared directories; an
intentionally stopped worker retains its stack in `pytest_ignore_collect`.
The successful make test uses independent normal pytest directory scopes
and one fresh retry of actual failed modules, preserving the existing ignored
compiler fixtures. The objtool retry also records a temporary undeclared
variable while its owner moves the code into the proper function. Both failed
attempts and passing retries remain under `results/aotinit-a3c/`.

## A running shell can read a changed script tail

On 2026-11-12, isolation job 609 completed all five targets, including a
successful full verifier census and measurement, then returned shell status 2
with an unterminated quote. Another committed edit had lengthened the shared
`tree_steps.sh` while its interpreter was executing the long loop. A later
`sh -n` on the current file passed; that does not describe the bytes the running
interpreter resumed reading. Keep the loop in a function and parse its call and
`exit $?` together before long work, so completion cannot read a changed tail.
This uses the single checkout without a script copy. The existing rung control
feeds the real script followed by an incomplete tail and exercises both a
successful step and a step returning 7. Completed target receipts remain valid
when reporting a separate trailing orchestration error.

## The shared index can change between add and commit (2026-11-16)

The application task explicitly added two real-time report files, then ordinary `git commit`
captured another lane's 158 already-staged archive moves as well. Published
`d2bc86e465` contains the two report files and those byte-preserving R100
renames. Staging explicit paths does not restrict what ordinary commit takes
from the shared index. The owning lanes were told the exact commit; the moves
remain committed, with no revert or duplicate archival operation. For later
owned changes in this session, `git commit --only -- <explicit own paths>`
keeps unrelated staged paths outside that commit. This is a response to the
observed shared-index race, not a new automated gate or classification rule.

On November 19, the application task's `git add` named only its analysis, but ordinary
`git commit` also included another lane's two staged legacy-script removals
(9418d4bf66). Explicit staging alone does not isolate a shared index. The
companion migration landed in CONFIGS cf88dbf49b; CORE subsequently removed
its briefly restored duplicate in 174a54013a and recorded the disclosure in
a3286c6355. No history rewrite or revert was used. `git commit --only --
<owned paths>` selects the owned paths while retaining other staged changes
for their owner. Check the actual commit paths before publishing, particularly
when another lane is moving files.


2026-11-20T04:42:51Z: the application graph control 1669 was submitted after a live shared Git index lock made the preceding commit fail. The shell continued to the submission because dependent commands did not stop on that failure. Its successful raw output remains an uncommitted-source diagnostic. Commit ad615aa88f then succeeded after the lock cleared naturally; committed-source control 1670 passed. Later dependent commit, dry-run and submission commands stop on the first failed command. The receipts are in experiments/unapproved-checks/tools-results.csv.


2026-11-20T07:56:52Z: the application task repeated the shared-index trap in e43fd75ec3: explicit add selected the native-extraction removal, while ordinary commit also captured concurrent staged network results, image-observation records and measurement-reader changes. The affected contributors were told the exact commit in the local coordination file and their lane inboxes. The committed foreign bytes stayed intact, and subsequent commits used git commit --only with owned paths. The source change's host controls passed separately; that does not attribute the other lanes' work or their validation to the application task.

On November24,the shared main had VERIFY commits while another lane's
new prepare.py was already on origin/main and remained locally untracked
with a newer working draft. The existing integration helper reported an
add/add conflict before changing files. After reviewing that one incoming
addition,its fetched Git blob was installed as the index base only (there
was no previous index entry); the existing helper then merged both layers
and refreshed clean files normally. The working draft was checked byte for
byte unchanged and remained unstaged against the fetched file. No foreign
source was edited or committed.172b099743 records the integration. This
case differs from an already staged foreign change or two independent
implementations; it does not resolve their conflicts automatically.

On November26,VERIFY's f15ede2a53 repeated the shared-document case:
an unrelated application progress paragraph arrived in docs/paper-1201/todo.md
between inspection and commit. Explicit paths and commit --only selected
the whole current file,including that paragraph. Its bytes and history
remain intact;the paragraph and its validation belong to the application author.
For a shared document,stage the reviewed owned hunk and commit that index;
commit --only would reread the whole working file and lose that isolation.
This is the existing ownership lesson,not a new check or workflow gate.
