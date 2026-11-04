AI-generated working material; must not be submitted or pasted into the submission.
# Replacing the stale paper draft

## Question

Can the paper now tell the AOT Linux-to-eBPF story, using the strongest existing runs while separating emitted, running and verified bodies, scoped-evolution mechanisms and conditional formal results?

## Setup

Observation: 2026-11-03 UTC in `yunwei356/ebpfos-dev`, `/workspaces/repository`, shared `main`. Entry revision was `ef7c65203bd2fd90cb6e37a6bd17e759f0e3ddca`. The paper directory was clean; unrelated dirty source and active lanes were preserved. Only `docs/paper` is edited or committed. No coverage command, kernel build, experiment or KVM guest was started by this lane.

Read the design, binding/migration requirements, binding paper criteria, measurement contract, source experiments and the top-level guarantee/remaining-obligation sections of `formal/mapping.md`. The results index located records but its statuses were not used as acceptance evidence. The old arena/handle/L1-L3 storyline was replaced with AOT bootstrap, original shared objects, typed publication and late selection at existing operation boundaries.

The current source comments pin these observations:

| Evidence | Source revision | Actual check |
|---|---|---|
| Minimal retained six measures | `5e5f4d082562f5e44739e3fec47c65e6b1e66455` | Parsed `experiments/measure/rungs/01-minimal/2026-11-02-02.csv` from both the checkout and that committed blob; empty live-replaceable preserved. |
| Network retained six measures | `9c095139d4a1cb008ce951779da48d75d66cb21d` | Parsed `experiments/measure/rungs/02-network/2026-11-03.csv` from the same two sources. |
| Minimal/network real boot | Their measurement recipes and raw roots | Both `boot-status.json` return codes are zero; actual stdout/stderr comparisons and console rows pass in `results/measure-nums-rung1-native49-live/boot` and `results/measure-nums-rung2-native42/boot`. |
| Boot setup and source identity | `6e75701de20ff951118b6ff6d8d1b0c5cae04173` | `experiments/aot/a3d/rung1/analysis.md`; native/AOT images and archived `results/rung1-minimal.tar.gz` exist. Captured source includes shared drafts. |
| Rung-1 workload timing | `6887b1da5c612702ccbfd6721894b70385de0711` | Recomputed medians/min/max from existing `experiments/perf/2026-11-02-rung1/results.csv`; batch phase is `baseline`, first-prompt phase is `boot`. All displayed values match the published analysis. |
| Network workload scope | `03f8ee2539cbe1494a3d5b5013b13c896fbd8532` | `experiments/perf/2026-11-03-rung2/analysis.md` and comparison records; no stable speedup or close-to-native conclusion promoted. |
| Scoped AOT mechanism | `d5414db85e91e12c155cbf522600a8782727a1e7` | `experiments/aot/aotdemo/analysis.md` and CSV; `results/aotdemo.tar.gz` contains final kernel/serial logs and switch CSV. Expanded final directory is absent. This is a separate partial-image fixture. |
| Formal guarantees | `79e6557723b7e0907d94d03063bd001dc7b78d22` | `formal/mapping.md` top-level rows and R1-R8 gaps. No proof or kernel test was rerun. |

The newer minimal CSV reports a denominator only. Its empty later-stage fields must not borrow admission or execution figures from another source capture. Verifier class replays likewise do not update the image-wide measures. Trusted counts are only the defined subtraction, with no new measurement metric.

## Results

| Deliverable/check | Result | Limits |
|---|---|---|
| Complete section draft | Written | Core UC1/UC2 experimental reports are not yet published; explicit M4/M5 placeholders retain that boundary. |
| Opening pages | Checked in rendered PDF | Problem, AOT/binding insight, measured minimal result and verified/trusted distinction occur before the second page ends. |
| Format | USENIX, letter, numbered, anonymous | Official style; only obsolete PostScript breakurl omitted for XeTeX, and unsupported microtype features disabled for that engine. No margin, font-size or page-limit tuning. |
| Quantitative provenance | Checked | Coverage macros have source commits/paths; timing table rows have source comments. No number filled from a TODO or results-index status. |
| References | Primary passages checked | Thirteen entries; no claim of full paper/artifact rereading. Source annotations record what each is used for. DynAMOS/Plugsched and whole-kernel WebAssembly retain explicit reading TODOs. |
| Workspace build | Pass with warnings | `make -C docs/paper TECTONIC=/workspaces/formal-inputs/tectonic/tectonic`; existing Tectonic, no installation. Fontconfig message, underfull boxes and Tectonic bibliography-change/rerun warnings remain visible. Final log has no undefined citations/references or overfull boxes. |
| PDF | Nine total letter pages | Includes references; comfortably within the body-page limit. Text/metadata anonymous check passed; visual inspection and final refresh recorded below. |
| Abstract | Early working text prepared | Must be updated for accepted results and author-reviewed by 2026-11-24, not registered as a placeholder. |

## Limits

This is a complete working draft with visible evidence gaps, not closure of the paper milestones. Both passing coverage cohorts include shared source drafts and need clean-source reproduction. Image installation plus finite workload parity is not proof that every definition was invoked. Verified claims cover the accepted tier and its stated contracts only. AOTDEMO and view-cost fixtures are not the measured full images. The general source/JIT/native-state bridge, complete-image live replacement, UC1/UC2, larger rungs and broad performance conclusions remain open.

The CFP was checked live at `https://www.usenix.org/conference/osdi27/call-for-papers`. It prohibits submitting largely AI-generated text and requires coding-agent disclosure. This draft must undergo human author revision; the implementation section and README preserve that actual publication constraint. No external publication or submission was attempted.

## Conclusion and next evidence

The stale model and title are replaced, with compilation, binding, formal boundaries, four evaluation questions, actual results, closest-work comparisons and limitations. The next paper update should consume committed UC1/UC2 reports, complete-image publication/return evidence, clean source captures and the next canonical verifier measurement. Keep each cohort separate and update the abstract after the body.

Final PDF review after the last rebuild passed: all nine pages rendered; contact-sheet and full-size opening/formal-page inspection found no clipping or overlap. The first two pages contain the problem, binding insight and the measured tier-separated result. PDF pages are US letter; text and metadata contain no author, institution, project identity or private repository URL. References and cross-references resolve with no undefined markers. Bibliography-rerun and underfull-box warnings remain recorded rather than suppressed.

The validated paper sources landed and were pushed in `1d8261dd5ed00d1200d4ed31761fc3f9f6e9f438` (`PAPER: replace stale draft with AOT Linux-to-eBPF story`). This record, build instructions and the early abstract follow as the documentation step.

## Follow-up: committed use cases and application evidence

### Question and setup

At the next PAPER turn, can the draft replace its unnamed use-case placeholders and incomplete performance discussion with the coordinator's actual milestones and the experiment lanes' committed evidence? Entry HEAD was `434615cd48fbe50ec8697253f8d9889e3b28e760`; the paper tree was clean. Work remains in the same shared main checkout and changes only docs/paper. No measurement, compiler build, kernel test or new guest was run.

### Results

| Item | Source | Paper update and limits |
|---|---|---|
| Coordinator's target and primary scenarios | `c9bbe8467d2c89dcb516fe75fe8f2e2ff966ac62`, docs/paper-milestones.md | M2 uses the delegated freeze target rather than claiming it is unset. UC1 and UC2 map to M8/M9. Actual image coverage is unchanged. |
| UC1 | `434615cd48fbe50ec8697253f8d9889e3b28e760`, experiments/usecases/uc1-specialized/plan.md, plan-review.md, compilation.csv, preflight.csv | Describes source argument specialization and identical-route generic control, peer/shared objects and externally maintained invalidation. Committed preflight bodies are trusted; diagnostics outside the specialization promise and unproven sync engagement are kept separate. Final M8 analysis and benefit are absent. |
| UC2 | `f650ac7cda54c443589b99f07745227da734f016`, experiments/usecases/uc2-agent-self-change/plan.md, plan-review.md, config.json | Describes process-proposed changes, the narrow identity/credential family, harmful proposals and distinct compile/verify/effects/publication outcomes. Final M9 admission/benefit results are absent. Other lanes' untracked proposal/runner work is preserved. |
| Repeated original batches | `6fb1370c62c1e4b4ad8e376c982103802436f0bb`, experiments/perf/2026-11-02-rung1/applications/results.csv, comparison.csv, analysis.md | The same frozen images do not reproduce the original large batch ratio. Table 3 keeps this unprofiled cohort separate. Existing successful rows/comparisons and raw application directory were checked. |
| Actual OpenSSL/Git/bzip2 commands | `1661a86f6ae5f3a6f5b739d0cd04da260f900594`, applications/extended-results.csv, extended-comparison.csv, extended-config.json | Added medians, full ranges and median paired ratios. Recomputed from the existing CSV and checked against its pinned Git blob. Synthetic workloads, shared load, expected Git difference status and overlapping ranges preclude a broad speedup claim. |
| Matched software sampling | `6fb1370c62c1e4b4ad8e376c982103802436f0bb`, applications/analysis.md, sampled-results.csv, callchain-results.csv | Qualitative allocation/fault/process-memory explanation; no sampling share is promoted to a latency partition or historical scheduling-delay measurement. |
| Closest work | DynAMOS primary Section 3/Figure 2 passages; Plugsched author README; Joel Severin Linux/Wasm author README | Added credited mechanisms and scoped comparisons. Direct DynAMOS PDF retrieval and the Plugsched paper fetch failed; indexed primary passages and author documentation are labeled honestly in bibliography comments. No uninspected absence or universal priority claim added. |
| Final build and render | Existing Makefile and Tectonic | Ten total US-letter pages including references, no undefined citations/references, no overfull boxes. All pages rendered; opening pages and both result-table pages inspected. First two pages retain the problem, insight and actual tier-separated counts. Text and PDF metadata reveal no project/author identity. |

Coverage remains the original named measurement cohorts. The table values were checked against the exact committed timing CSVs; the PAPER lane did not rerun experiments. Source-scenario descriptions introduce no unmeasured numeric result. All new empirical table values have adjacent commit/path comments. Main and standalone abstracts agree about the concrete use-case questions while leaving their results open.

### Limits and conclusion

This refresh makes the primary use cases concrete and corrects the incomplete performance discussion. It does not certify trusted UC1 bodies, finish M8/M9, establish autonomous assumption invalidation, close full-image replacement or prove broad native-relative performance. Full source reproduction and the mapped native/proof bridge remain open. The next update should consume the use-case owners' finished analyses and accepted/rejected results, then the next complete canonical image measurement. Existing running lanes, dirty files and artifacts were preserved.
