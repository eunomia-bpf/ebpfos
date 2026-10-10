# XADD32 descriptor guest control — 2026-10-09

Saved run: `results/p-xadd32-kop-kvm-20261009.tar.gz`. This review ran no compiler or guest. The recorded differential runs native Linux and eBPF separately; saved admission uses the canonical stock image/BTF.

| Rule / control | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Descriptor-mode LOCK XADD32/64 without IR alignment facts; preserve requested clobbers | Whole-image attribution belongs to WK; saved control stock-loads | 1,024 paired cases, zero differences; old words, wrapping sums and neighboring fields match. |
| Deliberately misaligned 32/64-bit words | Both rejected | `write_closure_driver` fails admission with `-EACCES`; these are rejection controls, not successful execution. |

The [CSV extract](p-xadd32-kop-kvm-20261009.tar.gz.001.csv) shows guest observations, stock-load verdicts, summaries and misalignment failures. LOCK accesses include forms with and without compiler memory clobbers; descriptor mode omits IR alignment facts for both widths. The saved `late_memory` and `following_alignment` options are false. This sequential comparison does not prove interruption or concurrency behavior, whole-kernel boot or universal equivalence.

Explicit invocations and tool identities are only those preserved in the extract; missing evidence remains missing. Success tokens and artifact/ELF classifications retain their original scope. Streamed log repetitions retain occurrence counts and first/last source coordinates, without repetition ordering. CSV observations are unchanged by condensation; prior reader revisions remain in Git history. No canonical images, IR/BTF or objects were copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `fef6511e`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
