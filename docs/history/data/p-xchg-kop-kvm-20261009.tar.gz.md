# Scalar memory exchange: saved KVM comparison

Saved run: `results/p-xchg-kop-kvm-20261009.tar.gz`, using canonical stock BTF/image paths recorded in the [CSV](p-xchg-kop-kvm-20261009.tar.gz.001.csv). This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Scalar XCHG32/64 exchange descriptor | Original family control loads on stock and canonical guests; no WK function gain measured | 1,024 separate native/eBPF cases, zero differences. Implicitly locked and explicit-LOCK forms retain old values, intermediate/final words and unchanged neighbors. |
| Descriptor alignment refusal | No admission | Deliberately misaligned 32/64-bit words reject loading `write_closure_driver` with `-EACCES`; refusal is not successful execution. |
| Optimized register-derived address | Family control only | Saved late-memory observation is enabled; following-alignment inference is disabled. The bounded comparison supplies no concurrency stress proof. |

The CSV retains summary fields, guest observations, commands, actual admission diagnostics and original source coordinates. The [host record](p-xchg-kop-20261009.tar.gz.md) separately retains the baseline failure and compiler controls. Source clobbers and pointer exchanges remain distinct from this scalar descriptor control; no arbitrary alignment, ownership, interleaving, whole-kernel closure or BusyBox boot is proved. Missing identities or outcomes are not inferred from success flags.

CSV observations are unchanged. Prior reader revisions remain in Git history. Repeated logs retain counts and first/last coordinates rather than repetition ordering; no canonical IR/BTF/images were copied.
