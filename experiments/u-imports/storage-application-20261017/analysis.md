# Apply source write rules to the expanded storage group

**97 functions: advanced 5, admitted 1, lost 0.** The newly admitted original
is `__kernfs_setattr`. All 15 earlier group admissions and eight separate
scheduler regression controls remain admitted. This applies existing compiler
rules to the complete frozen field-authority group; no new product rule or
field read assumption is introduced. [Every function](functions.csv),
[all final paired loads](loads.csv), [regressions](regressions.csv).

The comparison retains the last verified write tables for the earlier 77
members, after checking their exact object and table hashes. The other 20 use
the saved WK tables. All 97 object pairs are byte-identical. An initial
190-load comparison used the older WK tables for those 77 and rediscovered
15 known admissions; it is retained as diagnostic evidence and receives no
new-admission credit. The corrected 194-load comparison checks the two
scheduler roots first, then the remaining 95 together. Eight regression loads
precede it. [Baselines](baselines.csv), [identities](inputs.csv), [counts](counts.csv).

The five advances are set_fs_root and set_fs_pwd (now rejected for an untrusted
or expired stored value), __sha256_update (variable pointer offset),
ZSTD_decompressBegin (incompatible pointee), and __kernfs_setattr (admitted).
No earlier caller refusal is called advancement. Scheduler core still stops
at set_load_weight's store across inv_weight and padding, and at
asym_cpu_capacity_scan's missing containing-object proof for list_head+40.
The two allocator blockers were not rerun: pcpu_next_md_free_region's last
own-body admission has incomplete closure; pcpu_chunk_refresh_hint's last
source preparation retains escaping local storage and its saved native
boundary lacks pcpu_block_update.

A bulk-write candidate was tested and withdrawn. It extended source aggregate
coordinates to fixed copies and zero fills, but over all 97 bodies its only
three extra rows describe a local xa_state on the stack. They remove no
kernel-destination failure. Seventeen optimized-source host controls pass;
the candidate's four scheduler KVM loads advance/admit zero. Its compiler
sources, binaries and fixtures remain in raw replay; both product files were
restored and its test was removed from the product tree. [Candidate controls](withdrawn-candidate-controls.csv).
The initial unoptimized fixture expected no row for an interior record view
and failed; optimized source folds the out-of-object address as intended by
that control. Both fixture versions and outputs remain. No unsafe admission
or new bound fact is inferred from either metadata result.

Five admission KVM boots make 396 actual loads: eight regressions, four
candidate diagnostics, 190 initial stale-baseline diagnostics and 194 final
matched loads. No rejected program executes. Setup also retains the builder
launch refusal (the script lacked its executable bit; invoking sh repaired
it) and an attempted rename of already-retired guest staging after raw
outputs were preserved. Those are harness diagnostics, not verifier stops.

LLVM 18.1.3/BPFv4 and the identified Linux 7.1.8 build-6 L1 image retain the
existing typed-store/global-argument checks, one-million-instruction budget
and inherited 2,048-subprogram ceiling (upstream 256). No verifier, kernel,
KOperation or runtime-check change was made. The compiler changes only
pre-load field-write declarations here, so BPF instructions are unchanged;
per-call timing is unmeasured. This is own-body/native-boundary admission,
not an upstream-stock or all-eBPF closure result.

New field hints from inference/Linux annotations/proposals: 0/0/0; read
promotions: 0. PoC #1 failed its time box and remains unaccepted; complete
retry PoC #3 remains unaccepted. The larger 717-function published ownership
class still needs checked writers, initialization, publication and lifetime;
write coordinates cannot supply that proof. No whole-image batch or new
whole-source hint sweep ran.

**New linked-in-place gain at this admission checkpoint: 0.** The new original
and its exact write table passed common-runtime preparation and are offered
for an actual link check. [New admission](new-admission.csv). Execution,
per-call cost, per-process compatibility and agent evolution receive no new
credit at this checkpoint.

Raw: `results/u-bulk-source-access-20261017/`. Exact original/terminal IR,
saved/current/withdrawn tables, both candidate compiler snapshots, full
verifier and loader logs, KVM serial output and replay commands are retained.
One owned build remains active for common-runtime delivery and archive
retirement. No foreign output was removed.

## Common runtime delivery

**Linked in place: +1 whole image, +0 scheduler, +0 BusyBox.**
The common runtime prepares, verifies, installs and restores __kernfs_setattr
without a special entry adapter. Separate native, compiled and forced-failure
KVM guests pass the standard receipt reader: all ten entry-word comparisons
match, all eight nonzero jump targets decode correctly, normal and forced
rollback restore the native entry, and load/link/controller/recursion errors
are zero. Complete workload blocks match the native oracle. The forced-failure
arm intentionally reports workload failure and still restores the entry.
[Checked bindings](live-checked/functions.csv), [entry words](live-checked/entry-bytes.csv),
[workloads](live-checked/workload.csv), [summaries](live/summaries.csv).

The observer records four compiled member entries; no per-call timing was
measured. Entry installation, these four entries and restoration are witnessed.
Both offered bodies use the same source; no new per-process compatibility or agent-evolution result is
claimed. The original was absent from the frozen committed union ledger;
this one-function resident cohort is not a joint test with that whole union.
[Overlap](runtime-overlap.csv), [runtime identities](runtime-inputs.csv),
[reusable source/write-table handoff](live-handoff.csv).

Eight KVM boots ran in this step: five admission/diagnostic boots and three
runtime boots. Hints and read promotions remain zero. The acceptance PoCs
remain unaccepted. The replay archive and owned-build retirement follow this
verified delivery; compressed raw execution evidence remains.

The complete owned compiler/source/control/runtime replay is compressed; every archived file and link matches the live inventory. [Archive identity](archive.csv). It includes both withdrawn-candidate binaries and exact source/header closures, the final applied compiler, all 97 original/terminal sources and object/table pairs, the common runtime source/tools/SDK and final entry objects. Canonical images remain borrowed by their recorded hashes. The owned build retires after this archive record is pushed.

The canonical collector accepts this checked cohort and reports **2,555 whole-image / 286 scheduler / 153 BusyBox** named replacements, including __kernfs_setattr with an observed compiled entry. Our contribution is +1/+0/+0; the union is not one jointly resident kernel. [Canonical readback](canonical-readback.csv).

After archive commit `fdb95fb8a` reached origin/main, its SHA, all 5770 files and 1 link were checked again. Removed only the owned build (191,704,646 logical bytes) and 792 compressed duplicate object/table files (24,829,906 bytes); every duplicate payload remains in the checked archive. [Retirement](retirement.csv), [exact duplicate-to-archive mapping](retired-duplicates.csv). Full verifier/loader/serial/runtime outputs, source handoffs and the compressed replay remain. U build directories: 0. No foreign output was removed.
