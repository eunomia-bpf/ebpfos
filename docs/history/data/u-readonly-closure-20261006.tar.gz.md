# u-readonly-closure-20261006.tar.gz

Recorded 2026-10-10 from `results/u-readonly-closure-20261006.tar.gz`. Run date 2026-10-06 (name); lane U; stored allocation 19,890,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Raw candidate build, image-interface comparison, generated tables, regression
> and control reports: `results/u-readonly-closure-20261006.tar.gz`.
> `identities.json` records the actual splitter source/binary and frozen pass
> identities; `comparison.json` records the identical load rows and denied
> callee classes. The candidate image and compiled artifacts stay under
> `.build/u-effect-active/`, with one active kernel build.

Recorded command/input/tool observations:

- `u-readonly-closure-20261006/candidate/12673-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-current-compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/current-round/unified/functions/12673/entry.bc -o /workspaces/repository/.build/u-effect-active/current-round/unified/functions/12673/entry-0.bc
- `u-readonly-closure-20261006/candidate/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:43:06 UTC 2026
- `u-readonly-closure-20261006/candidate/14732-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-current-compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/current-round/unified/functions/14732/entry.bc -o /workspaces/repository/.build/u-effect-active/current-round/unified/functions/14732/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-readonly-closure-20261006/non-sleeping.txt`: __probestub_x86_fpu_xstate_check_failed
- `u-readonly-closure-20261006/non-sleeping.txt`: __probestub_bpf_xdp_link_attach_failed
- `u-readonly-closure-20261006/non-sleeping.txt`: bpf_jit_bypass_spec_v1
- `u-readonly-closure-20261006/native/native-build-3.log.gz`: /workspaces/repository/.build/u-effect-active/work/native/kernel-src/arch/x86/boot/compressed/error.c:
- `u-readonly-closure-20261006/native/native-build-3.log.gz`: ute_  _541( | (DbEtFfI_NdEe_cLlO_CtKa_gG("UcAoRnDt_e1x_tC_OaNcDq(uriarwe_:s"p i#n_l_oVIn file included from cA/workspaces/repository/.build/u-effect-active/work/native/kernel-src/arch/x86/boot/compressed/error.ck_:,A7:
- `u-readonly-closure-20261006/native/native-build-3.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#1)

The extract contains 104,481 observation/field/table rows from 1827 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 35,604 regular files and read 18,721 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-readonly-closure-20261006/btf-semantic-comparison.tsv: 44967 rows disagree with the table header
- u-readonly-closure-20261006/btf-semantic-comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-readonly-closure-20261006/final-context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-readonly-closure-20261006/candidate/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-readonly-closure-20261006/candidate/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-readonly-closure-20261006.tar.gz.001.csv](u-readonly-closure-20261006.tar.gz.001.csv), [u-readonly-closure-20261006.tar.gz.002.csv](u-readonly-closure-20261006.tar.gz.002.csv), [u-readonly-closure-20261006.tar.gz.003.csv](u-readonly-closure-20261006.tar.gz.003.csv), [u-readonly-closure-20261006.tar.gz.004.csv](u-readonly-closure-20261006.tar.gz.004.csv), [u-readonly-closure-20261006.tar.gz.005.csv](u-readonly-closure-20261006.tar.gz.005.csv), [u-readonly-closure-20261006.tar.gz.006.csv](u-readonly-closure-20261006.tar.gz.006.csv), [u-readonly-closure-20261006.tar.gz.007.csv](u-readonly-closure-20261006.tar.gz.007.csv), [u-readonly-closure-20261006.tar.gz.008.csv](u-readonly-closure-20261006.tar.gz.008.csv), [u-readonly-closure-20261006.tar.gz.009.csv](u-readonly-closure-20261006.tar.gz.009.csv), [u-readonly-closure-20261006.tar.gz.010.csv](u-readonly-closure-20261006.tar.gz.010.csv), [u-readonly-closure-20261006.tar.gz.011.csv](u-readonly-closure-20261006.tar.gz.011.csv), [u-readonly-closure-20261006.tar.gz.012.csv](u-readonly-closure-20261006.tar.gz.012.csv), [u-readonly-closure-20261006.tar.gz.013.csv](u-readonly-closure-20261006.tar.gz.013.csv), [u-readonly-closure-20261006.tar.gz.014.csv](u-readonly-closure-20261006.tar.gz.014.csv), [u-readonly-closure-20261006.tar.gz.015.csv](u-readonly-closure-20261006.tar.gz.015.csv).
