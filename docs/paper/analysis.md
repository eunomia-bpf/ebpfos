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
