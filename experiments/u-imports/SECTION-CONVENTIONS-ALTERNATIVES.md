# x86 alternative selection (2026-10-03)

The section pass now interprets single `alt_instr` entries from the pinned
`arch/x86/include/asm/alternative.h` layout. It evaluates the entry's feature
and `ALT_FLAG_NOT`, selects the old or replacement instructions from a four-vCPU
guest feature vector, and passes that body to P. Existing P whole-form rules
can still recognize the original form when they implement the same operation
for either variant (such as prefetch hints). Nested, symbolic, and unknown-bit
entries remain explicit asm for later lowering.

The matching image is
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`;
the optimized IR SHA-256 is
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`.
The named feature/bug vector came from all four KVM CPUs using this image,
with SHA-256 `f8c954dc7b4d625aee531b808c9fd4dca13a729f5f8f180a155c03e77ddbbeff`.
Its hash is recorded in the driver build inputs. The whole-image inventory
selects 815 of 1,693 alternative sites; 878 remain as asm. Raw vector and
inventory: `results/u-sections-20261003/cpu-feature-bits-v2.tsv` and
`results/u-sections-20261003/alt-selected-current.tsv`.

Paired canonical 999-function result with the same image, IR, KOperation
table, bound pairs and pinned P revision `33455a62f7e1814dcbfb484e1d00ba9f8b51afa3`:

| Run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Metadata-only section pass | 258 | 94 |
| Alternative selection | 260 | 94 |

`___task_rq_lock` and `get_fs_type` newly emit BPF but fail loading on
unresolved external BTF. No previous compile or admission pass was lost.
All three four-vCPU KVM batches exited 0 and recorded guest begin/end markers.
Raw coverage, compiler failures, and verifier logs:
`results/u-sections-20261003/canonical-alt/`. Native present, absent and
inverted-feature execution checks pass with
`python3 tools/componentizer/sections/test_alternative.py`; the metadata
section differential check also passes. These synthetic-entry admissions are
not live component execution. Arena isolation is not verification.

The canonical image disables `CONFIG_JUMP_LABEL` and `CONFIG_BUG`, so it cannot
exercise those conventions. Exception tables remain to be decoded and lowered
with P's fault-tolerant instruction interface. The canonical preflight still
uses original whole-image forms; it excludes 676 roots in both paired runs.
