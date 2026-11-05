AI-generated working material; must not be submitted or pasted into the submission.

# Human-author support packet

- Coordinator correction, 2026-11-03: human authors write submitted text and abstract; factual support only in this directory.
- `draft/`: complete working draft by assistant, in the official USENIX LaTeX template, on the operator's direction of 2026-11-03. The authors rewrite it before submitting.
- `notes/`: preserved historical AI manuscript/abstract, archived build recipe and visibly labeled PDF; prohibited for submission or copy/paste.
- `outline.md`: section/point notes, opening-page checklist, evaluation questions and limitations.
- `claims.csv`: candidate claim → exact committed evidence → status → limit; one candidate ledger, no acceptance inferred from status.
- `figures/`: generated CSV/TeX/PDF/SVG/PNG displays; all committed numerical inputs pinned in `generate.py`; no experiments launched by build.
- `related-work-facts.md`: checked primary-paper facts and explicit reading/access gaps.
- `agent-use.md`: coding-agent disclosure facts, missing provenance and identity-bearing material.
- `analysis.md`, `checks.csv`: this author-support task's validation and limits; not paper text.
- Binding evidence criteria: `../paper-milestones.md` and `../measurement.md`; results-index status column not used as evidence.

## Threat-model facts for authors

- Operator scope, 2026-11-03: admission catches programming bugs within modeled contracts; malicious authors/patches outside the protection claim.
- Demonstrated refusals: uninitialized/invalid registers and out-of-bounds stack writes in existing socket-context selftests; exact source and limits in `claims.csv`.
- Typed-pointer/range/field-authority refusals in real-fix replay: fixed versions also refused; no defect-selective catch or bug-detection rate established.
- Admitted semantic counterexamples: wrong return and stale credential answer; real iterator-protocol bug passes normal verification; effects refusal nonselective.
- Scope isolation partial per `formal/mapping.md`: equal visible input and permitted access premises; shared interactions retained; partial authority implementation and open native correspondence.
- Sources: `c1834a50fe66ce4c7aa5d48aeba44fddbc9f2e16:experiments/usecases/uc2-agent-self-change/` and `79e6557723b7e0907d94d03063bd001dc7b78d22:formal/mapping.md`.

## Format and authorship facts

Source: [OSDI '27 call for papers](https://www.usenix.org/conference/osdi27/call-for-papers), checked 2026-11-03; sections Submitting a Paper, Deadline and Submission Instructions, Identity Blinding, Abstract Registration.

| Item | Requirement |
|---|---|
| Length | 12 body pages including figures/tables; additional reference pages allowed |
| Layout | US Letter; two columns; 10-point Times/similar, 12-point leading; text block 7 by 9 inches |
| Readability | Numbered pages; black-and-white figures/tables legible without magnification |
| Template | [Official USENIX templates](https://www.usenix.org/conferences/author-resources/paper-templates); remove template author identities |
| Early review | Conditional on volume; at least first two pages; scope, understandability and significant-contribution potential |
| Blinding | Double blind; Research-track institutions anonymous; no explicit/implied identity; different anonymized system name from public presentations |
| AI | Largely AI-generated text prohibited; editing allowed; coding-agent development requires disclosure |
| Deadlines | Abstract: 2026-12-01, 22:59 UTC; paper: 2026-12-08, 22:59 UTC; hard, no extensions |
| Registration | Informative human-written abstract; no empty/trivial placeholder |
| Internal milestones | Packet: 2026-11-10; human abstract: 2026-11-24; owning milestone file for system/result freeze |

<!-- Format/date source: CFP URL above, checked 2026-11-03; internal dates: docs/paper-milestones.md at ac191b6b54f2a4c124c7a49f73415146b20ae9ea. These are requirements, not experiment numbers. -->

## Build the factual displays

```sh
python3 -m venv /var/tmp/ebpfos-paper-assets
/var/tmp/ebpfos-paper-assets/bin/pip install -r docs/paper/requirements.txt
make -C docs/paper PYTHON=/var/tmp/ebpfos-paper-assets/bin/python
```

- Run inside the matching Workspace repository; Git history must contain the pinned source commits.
- Root Makefile builds data displays only; no manuscript or abstract target.
- LaTeX executable absent in the inspected Workspace; data build succeeds without LaTeX. TeX table fragments have not been compiled in a human manuscript.
- Table TeX fragments require `booktabs` and `longtable`; full evidence tables may span pages and require human selection/typesetting for the final two-column paper.
- Minimal-image verified scope: 2,042 of 21,236 counted installed C definitions; 19,194 trusted bodies; assembly/aliases excluded; retained Native49/AOT51 cohort; no whole-kernel safety claim.
<!-- Number source: 5e5f4d082562f5e44739e3fec47c65e6b1e66455:experiments/measure/rungs/01-minimal/2026-11-02-02.csv; trusted count derived by subtraction. -->
- Generated cohort statistics never replace the owning raw observations; source CSVs remain the numeric authority. Missing cells remain milestone TODOs.
- Retained images/raw boot records checked; clean-source reproduction, complete-image runtime replacement and completed use-case benefit remain separate open obligations.

## Anonymity review inventory

- Real project name and public repository owner/URL; commits searchable against public development history.
- Git names/emails, Workspace owner/name, host labels, internal endpoints/paths, raw timestamps and boot banners.
- Project-specific namespaces, module names and theorem identifiers in plots, traces, tables and screenshots.
- PDF/SVG metadata, hyperlinks, supplementary archives and generated source comments; internal provenance must remain here, not be uploaded blindly.
- Agent/model response identifiers and vendor endpoints; disclosure must describe use without disclosing credentials or accidentally identifying authors.
- Related-work citations: normal third-person bibliographic treatment, including any authors' own prior work; no deliberate citation omission to hide identity.
- See concrete examples and unknowns in `agent-use.md`; no submission artifact has been certified anonymous by this packet.

## Refresh when evidence lands

- Inspect owning analysis, raw output and committed CSV before changing any claim or source pin; no promotion from a status label or in-progress file.
- Keep cohorts and verified/trusted/native tiers separate; record scope and failures; no zero for unknowns.
- Update existing source pin/data handling in `generate.py`, regenerate with Makefile, review figures, and update the single candidate ledger and related notes.
- Human authors reassess significance and conclusions; this packet supplies no submission-ready sentences.
