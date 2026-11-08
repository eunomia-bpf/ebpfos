# Conditional diagnostic pointer graphs, 2026-10-03

The generic entry-root pass can now bind a null synthetic pointer argument
whose source dereference depends on other source data, provided it can build a
complete bounded pointer graph. An explicit comparison of that argument with
null keeps the null input. The pass changes only the diagnostic caller: the
copied Linux function body and all verifier checks remain intact.

The complete paired BusyBox selection uses 993 functions executed on the
matching Clang/LLVM 18.1.3 image (SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`).
Both arms use identical linked IR, KOperation table, bound imports, ABI and
caller-context passes, and the same root pass source except for this rule.
The 724 unchanged unmapped x86 preflight stops were reused from the prior
complete set; the other 269 functions were rebuilt in both arms. All 220
emitted objects per arm were loaded in three real four-vCPU KVM guests. Every
guest reached `F_GUEST_END` and QEMU exit 0; Linux 7.1.8 used its stock
verifier.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing required-graph rule | 220/993 | 73/993 |
| Conditional graph rule | 220/993 | 74/993 |
| Change | +0 | +1 |

`update_deadline` is the only new admission, with no lost admissions or BPF
objects. Previously its second synthetic pointer was null and the verifier
rejected the source dereference as scalar memory access. The new caller gives
that argument a bounded graph and the stock verifier admits the unchanged
source. `rcu_segcblist_extract_done_cbs` advances past the same null-pointer
failure but then hits the verifier's pointer-spill restriction; it remains
rejected. The 38-function invalid-access pilot was 38/2 → 38/3 and identified
the same sole admission.

The pipe-write slice remains 4/16 compiled and 3/16 admitted in this paired
pipeline. These are synthetic-entry load admissions, not live replacement of
BusyBox calls; `D_L` is unchanged. Arena compat provides isolation, not
verification.

Raw coverage, input manifests, compiler logs, objects and complete guest logs:
`results/p-conditional-root-20261003/full/`. Frozen control and candidate
source snapshots and their compiler plugins are under
`.build/p-conditional-root-20261003/`. Generated assembly, linked IR and
duplicate guest initramfs copies were removed after the run.
