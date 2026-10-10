# Scalar locked increment/decrement — 2026-10-09

Saved host run: `results/p-incdec-kop-20261009.tar.gz`. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Bind LOCK INC/DEC32/64 descriptors when source alignment is unknown; preserve SF/ZF and source clobbers | WK admission unmeasured. Saved replay removes assembly sites from 198 functions, 17 core; none re-enter. | 57 host controls pass. [Separate saved guest record](p-incdec-kop-kvm-20261009.tar.gz.md): 1,024 native/eBPF pairs, zero differences; canonical stock admission; both deliberately misaligned widths reject. |

[CSV pages](INDEX.md) retain baseline/candidate comparisons, every named function leaving the assembly frontier, full core/opcode deltas, commands and failed controls. Saved assembly-site removals total 474 across INC/DEC forms: DEC32 344→137, DEC64 64→12, INC32 218→64 and INC64 819→758. MOV64rm also changes 3,875→3,870; that separate observation is not included in the INC/DEC total. Assembly removal does not establish stock admission or per-rule WK gain.

The baseline family codegen control fails; its original diagnostics remain alongside the final host suite. Host success and the bounded guest comparison do not prove arbitrary alignment, concurrent atomicity, interrupt behavior, whole-kernel closure or BusyBox boot. Missing identities, invocations or outcomes remain missing, and no fresh execution is inferred from saved success flags.

All indexed CSV pages are unchanged. Prior reader corrections remain in Git history. Repeated log observations retain counts and first/last source coordinates rather than repetition ordering. No canonical IR/BTF/images or objects were copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `521d2fa3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
