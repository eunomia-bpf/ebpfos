| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Apply landed scalar-address ABI rules b927f8734/beff0a7e0 to all7 WK unsized-pointer regressions | Advanced7, complete admissions0→7,lost0;newly linked1:`ds_clear_cea` | Existing ABI family:4096 result/state pairs per KVM window,six windows,zero differences;shared RT has five native-equal workload windows |

Raw: `results/v-entry-address-20261019/`. [Exact WK incoming hashes and verdicts](functions.csv),[only changed plugin](inputs.csv),[shared runtime](runtime/live/readback.csv),[frozen union3616→3617](runtime/headline.csv). No new lowering is needed: the existing pass-local checked-native alias rule recovers all seven;the same plugin also retains U's landed address-word metadata for native entries. Stock checks and inherited image limits stay unchanged. Scheduler297/827 unchanged. `ds_clear_cea` has1 IR NULL check,links/restores twice but has0 observed calls;the [reused family differential](../../p-asm-files/native-scalar-alias-20261019/kvm-family.csv) executes the native-backend ABI family,not these BPF originals. Timing is unmeasured. Five trace wrappers still fail entry emission;`cea_set_pte` still fails cold entry checking.

Fresh extraction with a different reader admits all7 even before the repair;it supplies no recovery credit. Both credited arms instead consume each WK row's exact cached incoming bytes. A proposed packet-type preservation change was withdrawn after that baseline exposed the mismatch. WK's next full-run delta remains pending;no separate whole-image batch ran.

After a513c3e17 was pushed,retired the completed owned build and compressed raw:[retirement](retirement.csv). No canonical input was copied or removed.
