# Copy candidate: admitted own body, unclosed real helper

Raw: `results/wk-20261012T115821Z/copy-candidate-readback/`; original KVM receipts remain in compressed P9 records cited by `readback.json.gz`. [CSV extract](wk-20261012T115821Z-copy-candidate-readback.csv).

Host readback verifies the pushed `wk-hubs-20261012T142911316018Z` result at compiler `39d6757b1407`, candidate image `b50432c09d3a`, with four guest CPUs/4096 MiB and unchanged verifier budgets. Both receipt ZIPs pass CRC checks. Re-parsing the actual copy verifier log confirms named global `_copy_from_user` admitted before the real global helper `__ebpfos_asm_role_rep_movs_alternative_s_kw0_u_` rejects at instruction 55: `R1 type=scalar expected=fp`. Overall load return is -13; the root's admission is retained. The selected two-copy-hub counts are 2 compiled / 1 own-body admitted / 0 closure-complete, same image/BTF/population delta 0/+1/0. No full-image or isolated-rule gain follows.

`copy_from_kernel_nofault` remains unmeasured: its cached load reports 8,193 jumps too complex, -28/ENOSPC, a full 67,108,863-byte diagnostic and no global success/start marker. The record explicitly marks verifier-log-capacity measurement limitation. It supplies no own-body rejection or admission. This candidate context differs from the active full guest `5685a9928bbe`, whose latest six-hub check stays 4/0/0 with delta 0/0/0; those measurements remain separate.

The first host assertion mixed machine `not_checked` with displayed `not checked`. The corrected reader compares the display label only at that layer; failed source/error and corrected results remain here. No compiler or KVM run is launched by this readback; entries were not executed. The complete full-wave verifier/closure results remain pending.
