AI-generated working material; must not be submitted or pasted into the submission.

# Paper working draft

Build in the eBPFOS Workspace:

```sh
cd /workspaces/repository/docs/paper
make TECTONIC=/workspaces/formal-inputs/tectonic/tectonic
```

A normal installation may use `make` with Tectonic on PATH, or the Makefile's pdflatex/BibTeX fallback. `main.pdf` is generated and not committed. Source edits and builds stay in this Workspace. `main.tex` is the entry point; `numbers.tex` transcribes the canonical coverage summaries with exact source commits. Timing values carry comments beside their table rows. No measuring command or report generator belongs to this directory.

The old Live Object Replacement draft is replaced. The current title is **Booting Unmodified Linux as eBPF**. There is no public project name, affiliation, acknowledgment or repository URL in the rendered draft. Provenance paths and source revisions stay in comments and this internal documentation. UC1/UC2 now name their committed scenarios: source argument specialization and process-proposed scoped changes. UC1 has committed trusted-tier preflight records; completed M8/M9 analyses and net-benefit/safety results remain TODOs. The standalone `abstract.txt` is an early working text, not an abstract registration.

## Venue and dates

Checked against the [OSDI '27 CFP](https://www.usenix.org/conference/osdi27/call-for-papers): Research-track submissions are anonymous, with at most 12 body pages including figures/tables, unlimited references, US letter, 10-point type on 12-point leading, two columns and a 7-by-9-inch text block. Pages are numbered. A volume-dependent early review reads at least the first two pages. The opening pages therefore contain the problem, binding insight and measured AOT boot result with its verified/trusted boundary.

- Complete working draft with evidence TODOs: 2026-11-10.
- Author-reviewed abstract text: 2026-11-24.
- Hard abstract registration: 2026-12-01 22:59 UTC.
- Hard full-paper submission: 2026-12-08 22:59 UTC.

The [official USENIX style](https://www.usenix.org/sites/default/files/usenix-2020-09.sty) is vendored. The sole style-file difference omits obsolete PostScript `breakurl`, which fails under Tectonic/XeTeX; `url` and `hyperref` remain. The preamble disables pdfTeX-only microtype spacing/kerning only for XeTeX. Geometry, fonts, title and section sizing are the official style's settings. These changes repair observed build failures, not page-limit tuning.

The CFP prohibits submission of wholly or largely AI-generated paper text and requires disclosure of coding-agent assistance in system development. This agent-produced draft is for human author revision and evidence checking. The implementation section has an explicit disclosure TODO. Do not submit this text unchanged or treat compiler success as submission readiness.

## Updating results

Read `../paper-milestones.md` and `../measurement.md` first. Read actual committed CSVs, configurations, analyses and raw receipts; `../results-index.md` is only a locator. Keep the configuration, source capture and tiers together. Never fill a blank measure with zero or combine a new denominator with another cohort's admission count. Never add a focused verifier replay gain to an image-wide count.

The present coverage sources are the retained minimal Native49/AOT51 cohort and the separate network Native42/AOT45 cohort. Both include recorded shared drafts, so clean-source reproduction remains a TODO. The separate AOTDEMO and untagged-view fixtures are described only within their own scope. `formal/mapping.md`, not a theorem name alone, controls formal prose. Remaining source/JIT/native-state correspondence is explicit.

M2 now follows the coordinator's delegated freeze target in `../paper-milestones.md`; the paper reports the actual measured share regardless. For M8/M9, consume the completed analyses, accepted/rejected cases, peer/shared-state observations, closest baselines and application results as they land. The later unprofiled application cohorts and software-clock diagnostics are kept separate from the original batch timings. Update the abstract last. No background watcher or schedule was created by the PAPER lane.
