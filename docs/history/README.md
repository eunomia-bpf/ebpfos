# Experiment history

Current results stay under `experiments/`. Complete technical content and round narratives moved here; source commands retain their original repository working-directory context. Historical native-route results are not current end-state coverage.

## Full report records

| Lane / report | Preserved record |
|---|---|
| M2 / BusyBox | [Rounds](2026-10-10-m2-busybox-set-rounds.md) |
| Static / indirect calls | [Rounds](2026-10-10-sc-static-calls-rounds.md) |
| Verifier types | [Rounds](2026-10-10-v-verifier-rounds.md) |
| Effects | [Rounds](2026-10-10-u-imports-rounds.md) |
| Assembly files | [Rounds](2026-10-10-p-asm-files-rounds.md) |
| Inline assembly | [Rounds](2026-10-10-p-inline-asm-rounds.md) |
| Planner compiler rules | [Rounds](2026-10-10-p-planner-rounds.md) |
| Opcode diagnostics | [Rounds](2026-10-10-p-planner-kop-opcodes-rounds.md) |
| Pointer/tag diagnostics | [Rounds](2026-10-10-p-planner-kop-pointer-tags-rounds.md) |
| Whole-image batch | [Rounds](2026-10-10-wk-whole-kernel-rounds.md) |
| Differential duty | [Rounds](2026-10-10-omp-differential-rounds.md) |
| Typed-memory prototype | [Record](2026-10-10-proto-typed-memory-gap-rounds.md) |
| Loop-shape prototype | [Record](2026-10-10-proto-loop-shapes-rounds.md) |
| Queued-layout prototype | [Record](2026-10-10-proto-queued-work-layout-rounds.md) |
| Self-rearming work prototype | [Record](2026-10-10-proto-rearming-work-migration-rounds.md) |
| Self-rearming rollback prototype | [Record](2026-10-10-proto-rearming-work-rollback-rounds.md) |
| Work reopening prototype | [Record](2026-10-10-proto-work-reopen-race-rounds.md) |
| Work request prototype | [Record](2026-10-10-proto-work-request-coalescing-rounds.md) |
| Wait-entry rebinding prototype | [Record](2026-10-10-proto-wait-entry-rebind-rounds.md) |
| Exclusive-wait ordering prototype | [Record](2026-10-10-proto-exclusive-wait-order-rounds.md) |
| Timer deadline migration prototype | [Record](2026-10-10-proto-timer-deadline-migration-rounds.md) |
| Call live values prototype | [Record](2026-10-10-proto-call-live-values-rounds.md) |
| Bootstrap loader stages prototype | [Record](2026-10-10-proto-bootstrap-loader-stages-rounds.md) |
| Exclusive wait flags prototype | [Record](2026-10-10-proto-exclusive-wait-flags-rounds.md) |
| Periodic timer count prototype | [Record](2026-10-10-proto-periodic-timer-count-rounds.md) |
| Callee visibility prototype | [Record](2026-10-10-proto-callee-visibility-rounds.md) |
| Syscall user memory prototype | [Record](2026-10-10-proto-syscall-user-memory-rounds.md) |
| Periodic timer rollback prototype | [Record](2026-10-10-proto-periodic-timer-rollback-rounds.md) |
| Epoll timer alias prototype | [Record](2026-10-10-proto-epoll-timer-alias-rounds.md) |
| Cold error outlining prototype | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
| Jit load placement prototype | [Record](2026-10-10-proto-jit-load-placement-rounds.md) |
| Inherited irq rcu prototype | [Record](2026-10-10-proto-inherited-irq-rcu-rounds.md) |
| Message publication prototype | [Record](2026-10-10-proto-message-publication-rounds.md) |
| Epoll oneshot state prototype | [Record](2026-10-10-proto-epoll-oneshot-state-rounds.md) |
| Native loop placement prototype | [Record](2026-10-10-proto-native-loop-placement-rounds.md) |
| Futex word migration prototype | [Record](2026-10-10-proto-futex-word-migration-rounds.md) |
| Native scratch placement prototype | [Record](2026-10-10-proto-native-scratch-placement-rounds.md) |
| Barrier scratch contention prototype | [Record](2026-10-10-proto-barrier-scratch-contention-rounds.md) |
| Futex signal restart prototype | [Record](2026-10-10-proto-futex-signal-restart-rounds.md) |
| Native call history prototype | [Record](2026-10-10-proto-native-call-history-rounds.md) |
| Native history recovery prototype | [Record](2026-10-10-proto-native-history-recovery-rounds.md) |
| Futex address reuse prototype | [Record](2026-10-10-proto-futex-address-reuse-rounds.md) |
| Core-size prototype | [Rounds](2026-10-10-proto-core-verifier-size-rounds.md) |

## Stopped experiments

[Archived directories and fixtures](retired-experiments/README.md) retain source, data and diagnostics. Old `experiments/` locations are compatibility links for existing tools; incoming document links use the history locations.

## Cleanup evidence

Initial cleanup: 198 shortened reports (maximum 451 words), 74 archived directories; original report bodies and compatibility paths checked. Relative links were rebased; runner repository lookups repaired. No compiler batch or KVM experiment ran for this cleanup.

[Compressed preservation, reference and path-resolution audits](../../results/docs-cleanup-20261010.tar.gz) include source snapshots/hashes, move manifests, link checks and the orchestration scripts. The [relocation lesson](../lessons/archive-relocation.md) records the root-lookup trap.

Follow-up: five additional planner trial directories (18 files) archived; V’s rule table condensed from 518 to 498 words with its full original retained. [Compressed preservation and reference checks](../../results/docs-cleanup-followup-20261010.tar.gz). No experiments reran.

5 existing prototype lessons restored to the grouped lesson index; source files unchanged. [Index preservation and link checks](../../results/docs-cleanup-lesson-index-20261010.tar.gz).
