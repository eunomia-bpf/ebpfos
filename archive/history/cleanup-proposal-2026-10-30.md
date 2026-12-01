# Cleanup proposal, 2026-10-30

This is a proposal for review. No historical result, script, policy rule or archive is being removed or committed by this step. Deleted tracked files have been restored with `git restore`. Draft archives and member indexes are set aside under `/workspaces/cleanup-inputs/deferred/`; the interrupted `rt-live` `.tar.tmp` is incomplete and is not a usable archive. The original files are present again.

The exception is the explicitly withdrawn execution-slot helper: its uncommitted source, callers and bytecode were removed on the maintainer's instruction. It was never committed. The later TESTLOCK instruction explicitly requests a shared lock for the full `make test` target; that lock is retained. Focused tests and KVM fixtures stay outside it. TESTLOCK does not reinstate build or guest slot limits.

The review table is [archive/experiments/cleanup/proposal.csv](../archive/experiments/cleanup/proposal.csv). Each row identifies its path and scope, tracked bytes and files, purpose, citations found in committed documentation, proposed action, reason and the design or maintainer instruction used to assess it. A directory's size includes its retained analyses and cited files; it is not a proposed archive size. A source path may have several rows when different parts need different decisions.

## Historical data

The proposed archive groups are historical result directories under `experiments/` and `archive/history/`. Keep every analysis and every cited CSV at its current path. Preserve all other results too: move eligible bulk into compressed archives only after approval, with an index naming each original member and recording its size and digest. Check the archive members against the original bytes before removing loose copies. Do not archive an active workstream's pending work. Preserve daily and weekly reports, the current measurement inputs and active experiment records.

Citation discovery reads committed Markdown documentation and analyses, resolves both repository and document-relative paths, and also checks literal path mentions. The CSV lists representative citing documents. A directory marked cited contains cited material; it is not evidence that every member is cited. Absence of a direct citation is a candidate-selection aid, not permission to discard results. Before an approved archive is made, check each member against the current committed references again, including referenced indexes and configurations.

## Limits and layers

Propose removing the six-GB start gate and its callers, the one-kernel-link-per-lane rule, the unrelated elapsed-time review rule and extra fixed resource partitions that have no matching numerical operator request. The recorded orphan-guest incident supports process ownership and bounded guest lifetimes; it does not establish a six-GB threshold or a three-worker ceiling. Those are separate rows so the actual safety protections remain visible.

Keep guest wall timeouts, parent-death handling, process-group cleanup, raw-output transport, safe shared-index commits and the requested scratch budget. The operator recorded orphan guests causing OOM kills and requested bounded, owned guest processes. The operator also requested the scratch budget and protection of reusable inputs. These have a concrete reason. TESTLOCK is a separate explicit request and is kept.

Propose retiring obsolete image builders, duplicate native-source orchestration, old native-journal workloads and standalone historical headline/report commands. These rows are scoped proposals: migrate any remaining production or diagnostic consumer before removing an entry point. Keep their historical analyses and results. Daily and weekly reports remain. Preserve the current single measurement command rather than creating another coverage report.

Keep build-time compiler and evaluation dispatch, Kbuild link integration, and content-keyed reuse where these connect the shared compiler and loader or prevent reuse of different inputs. Keep static ABI, type, shared-state, lifetime, link-unit and execution-context checks: the design calls for these safety properties. A gate that predicts whether a compiled body may be attempted is different from validating those properties. The compiler and JIT decide emission; verifier rejection routes to the trusted tier. Preparation, packaging and infrastructure errors remain errors, rather than reasons to leave a function native.

The table also identifies the frozen denominator-size check as a proposed removal. Historical frozen inputs remain evidence; they must not impose an old population size on the current configured image. The existing refusal inventory remains intact for the workstreams repairing those classes.

## Evidence and next step

The basis is `docs/user-instruction.md`, `CONTRIBUTING.md`, the design and staged-plan documents, compilation and linking rules, `docs/measurement.md` and `formal/design.md`. In particular, the recorded guest-ownership incident and scratch instructions justify the protections marked keep; no corresponding numeric start-memory threshold or per-lane link cap was found. The explicit current TESTLOCK instruction justifies the full-suite lock.

No pipeline execution or coverage gain is claimed by this report. Archive preparation previously checked completed draft archive members against their original bytes; interrupted drafts are not presented as evidence of successful archiving. Full-suite validation and focused pipeline/KVM evidence belong to their respective code changes.

Deletion and archiving await the maintainer's decision on this proposal. Meanwhile the shared compile, package, verify-or-trusted-load, JIT and link consolidation continues without deleting files. Its report will describe the mechanism and focused tests, without measuring coverage.

The operator subsequently approved CONFORM-002, 003, 005, 007, 008, 009, 010, 012, 025, 029, 030 and 036, and CLEANUP-001 through CLEANUP-004, for consolidation. These approvals are limited to their candidate-row scope. CLEANUP-003 merges only the duplicated verifier-first loader; JIT ELF export stays. Bulk historical archives and unrelated proposed deletions remain deferred. Code-map changes belong to ONECODE.
