# sch-frame-packing-20261016-09

Recorded 2026-10-10 from `results/sch-frame-packing-20261016-09`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/frame-packing-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/frame-packing-readback.md):

> Raw `results/sch-frame-packing-20261016-09/` retains the full source/control/preparation archive,actual KVM output and compiled-only provider triple. WK retains the compressed guest archive/serial,22 exact join command records,provider triple,source extracts and executed reader/checks under `results/wk-sched-compiler-refresh-20261016T211428Z/sched/frame-packing-readback/`. This analysis and four adjacent CSVs cover the addition. No canonical IR/BTF/image copies or new WK compiler/KVM/link/timing calls. Equivalent physical-type mapping and later verifier repairs remain separate work.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sch-frame-packing-20261016-09/constant-controls.log`: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/lk-unit-constants-gxgaqz4s/cut/functions.tsv'
- `sch-frame-packing-20261016-09/type-controls.log`: AssertionError: ('float-width-provider', '', ".build/sch-frame-packing-20261016-09/type-controls/float-width/provider.c:4:20: error: invalid operands to binary expression ('double' and 'double')\n    4 |  long y=(first.word^second.word)+third.word+x;\n      |          ~~~~~~~~~~^~~~~~~~~~~~\n.build/sch-frame-packing-20261016-09/type-controls/float-width/provider.c:5:29: error: invalid operands to binary expression ('double' and 'int')\n    5 |  first.word+=17; second.word^=31; third.word-=23;\n      |                  ~~~~~~~~~~~^ ~~\n2 errors generated.\n")
- `sch-frame-packing-20261016-09/unit-helpers.log`: 2049 host pairs match; private helper ABI/address identities retained; shared mutable state refused; default mode unchanged PASS
- `sch-frame-packing-20261016-09/constant-controls-final.log`: LK_UNIT_CONSTANTS_HOST_PASS equivalent Clang/per-function aggregate constants coalesced; 20 host results; layout/value/GEP/symbol/writable conflicts refused; KVM unmeasured
- `sch-frame-packing-20261016-09/compile-result-tests.log`: ----------------------------------------------------------------------
- `sch-frame-packing-20261016-09/compile-result-tests.log`: Ran 35 tests in 0.235s
- `sch-frame-packing-20261016-09/compile-result-tests.log`: OK

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 310 regular files and read 243 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-frame-packing-20261016-09/kvm-shape-rest/results.json.gz: text exceeded the reader limit; its size is recorded in the CSV
- sch-frame-packing-20261016-09/kvm-shape-core/results.json.gz: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [sch-frame-packing-20261016-09.001.csv](sch-frame-packing-20261016-09.001.csv).
