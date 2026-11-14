# will verify tree

Coordinator layout, 2026-11-14: yunwei356/ebpfos-dev on will owns verification;
phobos-vt owns configurations and image building. Each keeps one checkout,
kernel, persistent tree, base and image. Results cross Workspaces through Git.

KOPS prepares /workspaces/store/trees/edit-loop-native for 04-isolation after
existing jobs 604 (USECASE) and 607 (CONFIGS, units) finish. Their active work
is preserved. Pending configuration/boot jobs 608 and 609 were stashed so they
cannot switch this verifier tree back to network or launch an image boot.
KOPS will queue config, native, units and fixed verification controls; no AOT
image link, image boot or live measurement target. VERIFIED can reuse that
base and the resulting compiled units for label-only subsets and censuses.

Code ownership follows docs/implementation.md. KOPS owns KOperation semantics,
inlineasm fixtures and experiments/verifier/*/kops/. The shared CPU runner's
claim capture was supplied to PERF and landed in 01e16e24c6. The KOPS-specific
kops-fidelity caller now forwards KOPS_CLAIMS to that existing recorder's
--claims mode. Its exact one-line patch was supplied to VERIFIED at the move;
this scoped fixture entry belongs with KOPS's opcode checks. General verification
and census drivers remain VERIFIED's part. No competing runner is introduced.
