# u-narrow-gs-xadd-20261012.tar.gz

Recorded 2026-10-10 from `results/u-narrow-gs-xadd-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/narrow-gs-xadd-20261012.md](../../archive/experiments/u-imports/narrow-gs-xadd-20261012.md):

> Raw `results/u-narrow-gs-xadd-20261012/` retains compressed build/control logs,
> separate native/private/product KVM output, scoped source failures and
> `source-and-products.tar.gz` with selected inputs, frozen compiler sources,
> tables, executables and recipes. `shared-compiler-binaries.tar.gz` retains the
> actual reused compiler binaries behind the product-directory symlinks.
> The source archive includes the exact descriptor
> source and private carrier source, not images or canonical inputs. Field
> publication/lifetime inference, nullable core entry arguments and the
> remaining CPU operations stay open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-narrow-gs-xadd-20261012/private-kernel-build.log.gz`: E_LOCK_GUAR  D561_ | 1_(_lDoEcFaIlN_El_oUcNkL_OnCeKs_tGeUdA_RbDh(,_ nlaomcea, _type,l_l ock_t __u_npleorcckp,u ,_
- `u-narrow-gs-xadd-20261012/private-kernel-build.log.gz`: 585500 | # | dsetfaitniec  D_E_FaIlNwEa_ysL_OiCnlKi_nGeU AcRlDas_s_1#_#C_nOaNmeD#(#X_.t. c.l)a sCs_O#N#C_AnaTmEeN#A#T_Ec(oDnEstFrIuNcEt_oLrO(C_Kt_yGpUeA R*Dl_)1 _\CON
- `u-narrow-gs-xadd-20261012/product-kernel-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#2)
- `u-narrow-gs-xadd-20261012/bpf-matrix.log.gz`: ARITH_CASE name=partial_pointer_store admitted=0 errno=13 executed=0
- `u-narrow-gs-xadd-20261012/bpf-matrix.log.gz`: ARITH_CASE name=negative_offset admitted=0 errno=13 executed=0
- `u-narrow-gs-xadd-20261012/bpf-matrix.log.gz`: ARITH_CASE name=unsupported_flag admitted=0 errno=22 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 499 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-narrow-gs-xadd-20261012.tar.gz.001.csv](u-narrow-gs-xadd-20261012.tar.gz.001.csv).
