# Cleanup, 2026-11-08

Scope: retire full-rebuild image routes, use the persistent make tree, archive finished experiment records and retire unused old data. No compiler, runtime or verifier checks were added.

## Build and current inputs

Images use tools/aot/tree.mk through the queued experiments/edit-loop/pipeline_run.sh. rung.py retains LEVELS, level_fragments and configure. Measurement consumes generated images and receipts; it no longer prepares a ladder, compiles inputs, or invokes compile/export/link recipes. Rung function checks use the make tree. The existing formal target was restored in the forward correction c63aa3e4a1; no formal build was run by cleanup.

Live rung block-disk paths now name the make tree inputs. Historical A1 paths in runtime/aot/a1-format.md:114-116,130-133 remain because replacing the original pilot artifacts with current tree outputs would falsify the recorded experiment. The ptview examples now require explicit matched inputs.

The remaining live old-store references are tools/eval/whole_image/rebuild_snapshot.py:130,148,335: generic queued source snapshots still use the Git-blob hard-link pool. A mutable make tree is not an equivalent frozen snapshot. All 178,987 blob files had additional hard links, and no single-link orphan was found. The pool remains.

## Archive

48 top-level experiment families plus the finished aot/a3d/repro subtree were archived. 6,875 tracked source paths were relocated or merged into the existing historical catalog. Relative Markdown links and repository references were adjusted; original quoted maintainer words were preserved. Existing archive/experiments/rt-component-runtime/README.md retained its historical content and absorbed the former live index links.

Archived families: allbpf-20261028, audit, bisect, cleanup, conform, formal-f1, formal-f2, formal-f3, formal-f4, formal-f7, formal-f8, formal-f8-vla-extents, koperation, contributor-differential, onecode, org-20261025, org-20261027, p-inline-asm, p-native-record-20261028, p-native-whole-20261028, p-planner, p-unblock-callers-20261027, pctx-program-context, pipeline, plt-poc, pp-process-versions, reorg-20261103, results-archive, rt-component-runtime, rt-linking, sc-static-calls, sch-file-link, tree-triage-20261103, u-imports, u-linking, units, verifier-call-boundary, verifier-context-domains, verifier-program-families, verifier-sleepable-context-slots, verifier-sleepable-load-contexts, versions, wk-busybox-worklist, wk-census-tiers-20261026, wk-change-frozen-intake-20261026, wk-continuation-20261026T0225, wk-cpu-offset-rule, wk-link-regression-20261025.

Kept current families and one reason source:

- aot: docs/function-status.md
- asmjit: tools/aot/native_sequence_probe.py
- edit-loop: Makefile
- eval: tools/eval/baselines/tty.py
- m2-busybox-set: tools/eval/whole_image/checkpoint_delta.py
- measure: active pid 1324748
- norule: experiments/measure/post-norule/06-full/config.json
- p-asm-files: tools/eval/whole_image/context_readmission.py
- p-compiler: runtime/tests/test_inlineasm_codegen_kvm.py
- perf: docs/function-status.md
- proto: tests/constant-scalar-switches/test_guest.py
- refusals: experiments/wk-whole-kernel/extract/config.json
- rt-live: experiments/eval/accounting-agent-loop/run.py
- testclean: experiments/aot/a3d/rung1/compiler-snapshot/config.json
- u-verifier: experiments/p-compiler/c1/config.json
- usecases: docs/function-status.md
- v-linking: docs/function-status.md
- v-verifier: experiments/wk-module-cut/attribute_regressions.py
- verifier: docs/paper/draft/sections/eval.tex
- vpointer: docs/paper/draft/sections/eval.tex
- wk-busybox-open: tools/eval/whole_image/open_image_watch.py
- wk-change-rerun-20261026: experiments/usecases/uc2-agent-self-change/real-bugs/config.json
- wk-change-study: experiments/wk-change-rerun-20261026/config.json
- wk-module-cut: tools/eval/whole_image/checkpoint_delta.py
- wk-whole-kernel: tools/eval/whole_image/checkpoint_delta.py

The function-table receipt CSV was byte-identical before and after both archive passes. Its cited receipts and analysis stay at their configured paths.

## Validation

The first cleanup test run found a missing snapshot-test local and was corrected in c63aa3e4a1. Subsequent focused run: 25 passed, 4 subtests passed; make-tree sync/extraction/native-retention test: queued job 528 succeeded. The later measurement-only cleanup: 16 passed, 4 subtests passed. No duplicate heavy image build was launched.

## Disk decision

The accompanying results.csv lists every old input directory and both stores, observed sizes, bare-filename match counts, actions and reasons. Rounded sizes came from the same-window du observations; the two store sizes and repro allocation are recorded in bytes. Bare-filename matches include common names and are not, by themselves, proof that two artifacts are the same cohort. Current name references, actual consumer configurations, running processes (cwd, fd, exe, mappings) and active/queued request arguments were considered together. No process environment was read.

Repro records and small results CSVs are retained under archive/experiments/aot/a3d/repro/. The archive was pushed before deletion. The old repro directory was then retired: it has no current consumer, and its only remaining current name mention is the verbatim historical operator quote. The autobind alias was removed; it was not a separate allocation. link-inputs stays.

The current build job 527 uses only the persistent make tree. trees, queue, ccache, store/kernel, the canonical toolchain and ebpfos-phobos are excluded from cleanup. The existing pytest installation under measure-inputs/test-python remains reachable.

## Maintainer-only design wording

# CLEANUP maintainer handoff
Only the maintainer edits docs/design/.
docs/design/engineering.md:112: | `boot` (check B) | native and AOT images, workloads | paired workload comparison | `tools/aot/rung.py`, function checks |
Replace the Today entry with `tools/aot/tree.mk`, function checks.
docs/design/engineering.md:115: `python3 -m tools.eval measure --rung 01-minimal` already drives most of this as one command. It is the base: its steps become these stages, and other routes move onto it or are removed.
Replace with: `tools/aot/tree.mk`, reached through the queued `tools/aot/pipeline_run.sh`, is the only image build entry; `tools.eval measure --config TREE/inputs/measurement.json` consumes its generated outputs.
docs/design/engineering.md:184: 1. **Queue and snapshots around the existing command.** `measure --rung` runs through Pueue from a source snapshot, with durable jobs and one set of resource rules. Accepted when rung 1 runs this way, survives a killed worker, and a workstream is woken at the end with no polling. From here on, no workstream starts a heavy job outside the queue.
The removed entry is `measure --rung`; update only that reference to the queued pipeline_run.sh / make tree.
Configuration references to rung.py remain valid.

## Experiment links to relocate (old sentence, maintainer-owned)



## Completed disk result

Removed 74993 files and 1307 directories under /workspaces/repro-inputs, plus the /workspaces/autobind-inputs symlink. Last-link allocation reclaimed (including directory metadata): 10499731456 bytes (9.78 GiB). One shared file link was removed without crediting allocation at that unlink. This accounts for removed allocations, rather than a noisy before/after filesystem-free comparison while another build is writing.

The final receipt inventory retained all 281 baseline rows unchanged. It has 282 rows because upstream integration brought in one other workstream receipt, experiments/usecases/uc1-specialized/codegen/e1-support/current-receipt.json (tested producer 6601a3aa29d8e7452fdeb66d31cd8305614c350f). Cleanup did not generate or claim that performance result. The immediate pre/post archive CSV comparisons were byte-identical. pytest remains reachable in measure-inputs/test-python.

## Commits and publication

3b4bc53b0f retired full-rebuild routes; c63aa3e4a1 corrected the snapshot test local and restored the independent formal target; 6e3f891a74 moved live workload disk inputs; 684aacb30e archived experiment routes (integrated and pushed in 10870ee1b9); addb327b52 removed the remaining compile/export/link recipe execution from measurement. Post-commit light queue test 529 succeeded.

The required commit helper created the archive commit. Its per-file post-commit index updates held the shared publication phase for the large relocation. The same explicit paths were finished in one batch in that existing preserved private index; unrelated staged paths were preserved (zero were present), and the 1,179 original skip-worktree flags were restored. The original helper then integrated and pushed. No running build was stopped.
