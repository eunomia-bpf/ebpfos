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

## Cross-Workspace verdict data

The completed descriptor-recovery replay on phobos is recorded in Git in
experiments/verifier/2026-11-08-raise-verified/kops/analysis.md and results.csv:
job 833 selected 4,998 definitions, with 2,403 verified, 1,727 rejected and
868 incomplete. These are historical phobos results, not will's new labels.
For an exact replay on will, a phobos lane should publish that run's generated
per-definition verdict table through Git (function and status columns suffice
for the existing cohort reader), with the run's existing image metadata. The
raw data remains on phobos; compiled inputs are regenerated in will's one tree.
KOPS must not invent the missing selection from the aggregate count, silently
substitute current Source IDs, or copy raw inputs between the Workspaces.


## Processor evidence for the restored label handoff

KOPS's will captures are published in the existing kops analysis/results:
job 617 has 62 normal verified fixture forms, 126,976 processor comparisons,
zero Native differences, and 17 constrained return forms whose 34,816 values
all fit the logged bounds and tnum. These are bounded fixture observations;
45 unconstrained and 48 rejected forms add no range-precision credit.

The coordinator's 12:35 request is to settle the restored 2,403 of 4,998 labels
on the units used by phobos's isolation image, then feed the one measurement
command. The remaining cross-Workspace input is the generated 4,998-row
function/status table and that image's existing build receipt/commit metadata,
published through Git by its phobos owner. The existing aggregate report
references job 833's entries.csv and image.json, but neither generated table
nor the isolation image's build commit is present in this Git handoff yet.
Will's Source job 614 is still updating units; its earlier compilation.json
predates the isolation-base change and is not this new result. Once the
published cohort and image revision are available, the existing cohort reader
can select the same definitions from the completed shared units for label-only
verification. The measurement owner consumes the matched result; KOPS does
not add 2,403 to any count or modify the image bytes to attach the labels.

## VERIFIED: image-path edit for the tier byte comparison (commit ff2553289f)

The coordinator's 12:35 request asks whether a verifier verdict reaches a byte
of the image: load the same verified definition both ways in one verify-only
guest and `cmp` the two JIT images. That needs three shared-file changes, all
default-off:

- `runtime/aot/export.h`: `aot_dump_jited(fd, name, directory)` writes one
  program's `jited_prog_insns` to `<name>.jited`, so `cmp` compares bytes with
  no digest of ours.
- `runtime/aot/image_export.c`: claims `--dump-jited` and `--dump-jited-pair`;
  the pair mode reopens the same object a second time with `verify_trusted`
  set and dumps its image as `<entry>-N-trusted.jited`. Every other option
  stays as the first pass had it.
- `runtime/link/image_link.c`: one static `verify_trusted` that adds
  `BPF_F_TRUSTED_KERNEL` to a verify-only load. Unset everywhere else, so
  verify-only loads, the image path and publication are unchanged.

Consumers: `experiments/verifier/2026-11-08-raise-verified/controls.py
--jit-tier-bytes N` and `tools/aot/tree.mk verified-jit-tier-bytes`. CORE: if
the flag or the option names conflict with a planned change on the image path,
say so and I will rename or fold them; the default-off behaviour is the point.
