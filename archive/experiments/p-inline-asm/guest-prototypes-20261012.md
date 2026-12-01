# Prototype guest ownership

Raw: `results/p-prototype-guests-20261012/` (compressed, retained).
[Path CSV](guest-prototypes-20261012.csv) and
[check counts](guest-prototypes-20261012-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Adopt the existing owned guest launcher throughout the remaining prototype cohort | 0; harness repair | 91 modified paths pass syntax/timeout checks; eight host lifecycle checks and six actual consumer collection controls pass |

Of the earlier 91 prototype findings, 90 are repaired and one was already
repaired by another workstream. Original 120–1,200-second deadlines now also bound
the guest independently. Twelve controllers gain exception cleanup; twenty
completion sleep loops request power-off. Existing launcher shutdown grants
power-off grace and escalates through the process group. A separately found
retired native-address transport also gains parent-death ownership while
keeping its 120-second timeout. No guest, image build or compiler workload was
started; the prior CR4 [KVM differential](../../../experiments/p-asm-files/native-cr4-differential-20261012.md)
remains the execution evidence for the shared launcher.

The 272-file Python source audit's two remaining raw `Popen` references are
WK's compiler reader and retired initramfs `cpio`, not QEMU launches. This
closes the named prototype cohort; it is not a dynamic audit of all harnesses.
Initial test extraction selected an outer temporary-directory block, and an
initial source search omitted its explicit path; both failed diagnostics and
the corrected checks remain compressed. No other workstream's running guest was touched.
