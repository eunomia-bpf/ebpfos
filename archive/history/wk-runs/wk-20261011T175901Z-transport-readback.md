# WK: two incomplete first-attempt guests

Raw: `results/wk-20261011T175901Z/transport-readback/`, preserving the exact compressed serials from `kvm/88.serial.gz` and `kvm/97.serial.gz`, the frozen collector excerpt, host readback recipe and observation. The [302-row CSV](wk-20261011T175901Z-transport-readback.csv) is 34,360 bytes and includes all 256 expected load candidates with their names and complete-object cache hashes. This is a bounded readback of these two failures; it does not census the other batches or add KVM loads, compilation or body verdicts.

Both saved QEMU invocations use real KVM, four vCPUs and 4,096 MiB RAM on the frozen L1 image SHA256 `2cb639d4f87177aae21a23d5a59b6914f900fe6633362b2c9a5e0aac74823bb1`. Loader SHA256 is `34ab875dc7d34d9f96289949a9dd13cc31667257582e1af93186641471be80ea`; full descriptor BTF is `f1a04c50800327f51d1561e35b6e0b0c2bf3bda99b15324f5c9020d8d17e3491`. Kernel configuration and verifier limits remain unchanged. Source entries are never executed.

| First-attempt batch | QEMU return | Readiness / result begin | Result end / completion | Observation |
|---|---:|---|---|---|
| 88 | 0 | absent / absent | absent / absent | Boot-ROM output followed by the controller's signal 15; no panic recorded. Underlying boot cause unknown. |
| 97 | 0 | present / present | absent / absent | Loader terminated by signal 9, then `Kernel panic - not syncing: System is deadlocked on memory`. Allocation and individual-function cause unknown. |

Neither batch has a saved result archive. Each supplied zero complete measurement triplets for its 128 expected loads. Candidate membership comes from the frozen collector's ordered 17,830 complete-object contexts, excluding the eight cached triplets, then slicing the resulting 17,822 first-attempt candidates into batches of 128. Original names are joined to the original inventory; auxiliaries retain their compiler names. Missing measurements are neither own-body admissions nor verifier rejections. No host OOM-counter comparison was performed.

The retained collector uses a 120-second pre-readiness transport bound and 1,800-second guest deadline; this observation did not independently measure either guest's elapsed time. After first-attempt guests finish, it retries only loads without complete triplets in individual guests, preserving four vCPUs, 4 GiB RAM, compiled objects, image, loader, authority table and verifier limits. Recovery and the full saved-log/closure audit remain pending at this readback. A zero QEMU return does not establish successful export; guest 97's explicit panic must remain distinct from guest 88's pre-readiness termination.

The compressed serial copies are byte-identical to the parent raw files. The frozen excerpt is taken from the saved runner used by this run, rather than the subsequently changed live runner. Independent readback checks the table, raw markers, QEMU settings and absence of result archives. Canonical IR, BTF and images are referenced in place; no active load objects, intermediate units or cache payloads are deleted by this step.
