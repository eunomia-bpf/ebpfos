# A3d preparation

Prepare all six configurations now, before waiting for AOT boots. The command
is python3 -m tools.eval measure --prepare-ladder followed by config.json.
The cumulative fragments are minimal, networking, filesystems, isolation,
BPF subsystem, and the retained full kernel configuration. They are resolved
by the kernel's own Kconfig; resolved configs remain with each rung's inputs.

All native builds use tools.compiler whole-kernel build-source-image, which
retains that configured image's linked source IR. The shared source inventory
reader and compiler pass process that rung's own IR. The final ELF and C
inventory define the denominator. Counts are never projected from a larger
rung. One expanded build at /workspaces/measure-inputs/build is reused for
all rungs; durable inputs live under /workspaces/measure-inputs/rungs/.

The current compiler pass uses the retained WK 20261029 snapshot, its recorded
lowering recipe, and the rung's native ELF for type data. The existing runner
still consumes its recorded canonical CPU/assembly support tables; that
limitation stays explicit and does not imply a fully refreshed compiler.
New failures go to the owning lane. No verifier load or boot occurs during
preparation. Rung execution measures follow separately after the AOT image
boots and matches native. Full measurement and preparation remain in progress;
no denominator or compile count is claimed before its build completes.

Raw preparation logs: results/measure-ladder-20261030/. The earlier broad
measurement was explicitly stopped to reuse its one build for this ladder;
its raw output and negative exit remain under results/measure-2026-10-30/.
