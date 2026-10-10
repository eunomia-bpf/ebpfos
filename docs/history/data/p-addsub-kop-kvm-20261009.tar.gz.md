# Scalar locked add/subtract: saved KVM comparison

Saved run: `results/p-addsub-kop-kvm-20261009.tar.gz`, with canonical stock BTF/image paths retained in the [CSV](p-addsub-kop-kvm-20261009.tar.gz.001.csv). This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| LOCK ADD/SUB32/64 descriptor forms | Original family control loads on stock and canonical guests; no WK function gain measured | 1,024 separate native/eBPF cases, zero differences: SF/ZF, register inputs, signed imm8/imm32, wrapping deltas, final words and unchanged neighbors. |
| Descriptor alignment refusal | No admission | Deliberately misaligned 32/64-bit words reject loading `write_closure_driver` with `-EACCES`; refusal is not execution success. |

The CSV preserves actual admission diagnostics, commands, summary fields and source coordinates. Flags and void outputs cover forms with and without compiler clobbers; helper alignment facts are absent. Late-memory and following-alignment inference are disabled. This sequential comparison supplies no concurrency proof. The [host record](p-addsub-kop-20261009.tar.gz.md) preserves its separate baseline failure and initial/final controls.

The bounded control establishes no arbitrary alignment, ownership, interrupt behavior, whole-kernel closure or BusyBox boot. Missing identity or outcome evidence is not inferred from a saved success flag. CSV observations are unchanged; prior reader revisions remain in Git history. Repeated logs retain counts and first/last coordinates rather than repetition ordering. No canonical IR/BTF/images were copied.
