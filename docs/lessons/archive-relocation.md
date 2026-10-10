# Archiving runners can break repository lookup

Fixed-depth parent lookups point into `docs/history/` after relocation; aliases do not help when a runner resolves its path or changes to its physical directory.
Retained runners now locate the repository by `AGENTS.md` / git; canonical inputs and original commands remain at their existing paths.
Evidence: `results/docs-archive-root-20261010.tar.gz` (six old/new-path controls; no census or KVM run); relocation rule: `AGENTS.md`, Git workflow.
