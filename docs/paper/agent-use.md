# Coding-agent disclosure facts for human authors

- Fact notes; no disclosure paragraph for adoption; authors must verify and write the disclosure themselves.
- Policy facts and verified source: `README.md`, Format and authorship facts; human authors write the disclosure.

| Fact or unknown | Repository/session evidence | Human follow-up |
|---|---|---|
| Operator supplied the whole-kernel/AOT/scoped-version goal and design constraints | `../user-instruction.md`, `../design.md`, `../paper-milestones.md`; current operator instructions | Distinguish human design decisions from agent implementation choices |
| Parallel implementation, verifier, formal, measurement and paper lanes used coding agents | Lane records under `experiments/`, `formal/`, `docs/`; dated commit messages and analysis files | Reconstruct exact roles and human review from original logs; no invented fraction of code |
| Compiler/verifier/JIT/image path, experiment scripts and tests developed with agent assistance | `experiments/aot/`, `experiments/verifier/`, `experiments/perf/`; code/test paths named in `formal/mapping.md` | Author inventory of agents, work performed and validation; commit author alone does not identify model or human contribution |
| Formal claim authority is the correspondence mapping, not an agent's prose summary | `79e6557723b7e0907d94d03063bd001dc7b78d22:formal/mapping.md` | Human inspection of assumptions, gaps and theorem/build artifacts |
| UC2 includes a model-proposed implementation as part of the studied system | `f650ac7cda54c443589b99f07745227da734f016:experiments/usecases/uc2-agent-self-change/model.json`, `model.c`, `plan.md`; execution and threat-model limits at `c1834a50fe66ce4c7aa5d48aeba44fddbc9f2e16:experiments/usecases/uc2-agent-self-change/analysis.md`; recorded model role `local-small` | Exact proposal context, compiler/verifier decisions, differential tests and runtime outcome; bounded publication/restore completed; stable benefit not established; semantic mistakes remain admitted |
| Storyline delegated to coordinator by operator | Coordinator/operator correction dated 2026-11-03; `../paper-milestones.md` | Final human storyline and submitted wording |
| assistant PAPER lane previously generated manuscript/abstract text | Historical paper commits `1d8261dd5ed00d1200d4ed31761fc3f9f6e9f438`, `58d4c43e4775650d8e5086091b462937aff84572`, `9693fb573a92c7c6f12103d107037f849b444a28`, `7b63fe44c71c8d55bff2029c1fc7372832575b87`; now preserved in `notes/` | Exclude from submission and copy/paste; editing it lightly does not establish human authorship |
| Corrected PAPER role: preserve prohibited material; factual outline, evidence ledger, reproducible data displays, primary-paper fact checking | Current change under `docs/paper/`; `generate.py` reads pinned committed records and launches no measurements | Authors choose evidence, validate figures and independently write submission |
| Exact model versions, prompts, code fraction, human review coverage and agent effort are not established by this packet | No complete audited provenance inventory selected | Obtain from original operator/agent logs; do not infer or fabricate |

## Identity-bearing evidence: internal use only

- Public project name `eBPFOS`, repository owner/path `eunomia-bpf/ebpfos`, Git history and permanent public commit links.
- Operator account `yunwei356`, author names/emails in Git and archived bibliography comments, Workspace names and paths.
- Host names, internal domains/addresses, raw boot banners, serial strings, module/theorem namespaces and file paths in experiment logs.
- Model response identifiers, endpoint/vendor details, timestamps and public development posts where they cross-link to authors.
- `notes/` PDF metadata and old author block; all archived text explicitly prohibited for submission reuse.
- Checked prior-paper authors and citations: bibliographic facts to cite normally; distinguish from self-identifying repository metadata.
- Human authors choose anonymous labels using the CFP requirements recorded in `README.md`.
- Internal evidence retains exact provenance; submission-facing figure labels, captions, metadata and supplementary artifacts require human anonymity review.
- Credential/secret values excluded from this packet; no reason to copy them into disclosure material.
