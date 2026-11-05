# Independent result review

Fresh reviewer e7_gdb_result_review inspected the actual gdb-witness-02 records, source and driver read-only, without builds, guests or checker calls. Verdict: valid supporting E7 evidence; application improvement remains unestablished.

The reviewer independently correlated publisher fd75/program10 with the exact BTF target body at0xffffffffa000014c, length98. Both A-selected audits trap at that entry with matching bytes. B's audit while A remains selected and A's original-rule audit complete without a hit; their manual T02 stops are outside the JIT. All four audits report zero errors. Debugger detach returns OK before the timing matrix. Rollback is followed by65,536selected metadata calls and a complete lsattr audit.

Recomputed results: compile/package35.188743101s; proposal-to-first-active39.581831738s; publish-ready46.935671ms; median18switches61.0815us; rollback0.841038ms. Application paired selected/original median1.0260537062,2of9faster, original/selected cell medians25.731159/26.422165ms. Scanner paired median0.9714829422,6of9faster, medians26.446374/26.041516ms. Peer47,036,416checked ioctls and22,967regular audits, plus1controlled B audit absent from peer.csv; zero observed output errors.

Reporting corrections incorporated:235->211 are JIT bytes (image_link.c prints jited_prog_len), not instruction counts; current fdinfo reports verified_insns33. gdb-witness-01's stale register data earn no execution credit. Observations are bounded first-entry witnesses, not call counts or universal noninterference; QEMU thread tags identify vCPUs. Peer phase labels can straddle updates. This reuses the existing real contributor proposal with operator-required assertion removal; the aborted vm_stat_account continuation produced no proposal.

The historical mask-normal-03 review accepted lifecycle/output observations with no direct witness and application ratio1.286217; its original instruction-count label is corrected here. The new witness closes that gap, not the gain claim.

The native-original/BPF-candidate comparison, retained kernel/compiler identities, shared-host noise, read-only metadata workload and absent stock comparison remain limits. Effects checking stays disconnected. No newly diagnosed model defect or defect-catching rate is established. No further run is necessary for this bounded result.
