# Core hub assembly requirements: historical diagnosis

Raw: `results/p-core-hubs-20261009.tar.gz`.
[Key extract](p-core-hubs-20261009.tar.gz.001.csv) preserves hub failures,
commands, compiler/plugin/input identities, controls and the earlier analysis.
This archive review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Report unbound assembly requirements in the normal compiler pipeline | Zero; none of the three checked hubs compiled | Host MC and WK reporting controls recorded; execution was not performed because fault-instruction lowering was unavailable. |

`sized_strscpy` retains MOV64rm Linux exception recovery type 20, requiring
recovery-register state. `copy_from_kernel_nofault` retains typed CPU/context
storage requirements plus type-3 exception recovery for 64/32/16/8-bit loads.
`_prb_read_valid` retains segmented MOV32rm needing typed CPU/context storage.
These remain open compiler requirements, not stock-verifier admissions.
Earlier backend failures are retained: invalid register/token names and
failure to allocate output register constraint `q` in the frozen source unit.

The saved controls report 62 host MC checks and 37 WK reporting checks. A
concurrent U source snapshot failed the existing pointer-template control;
the experiment used committed `asm_inline_lifter.h`, retained the initial
probe's source/binary and preserved shared U files. LLVM identifies Ubuntu
18.1.3; the extract records the exact build command and inputs, including
historical WK `091650`/`121314` references. The saved statement that `121314`
was still loading is historical, not today's WK status or rule attribution.

The CSV preserves selected full-log observations and their source positions.
Repeated identical lines retain counts and first/last coordinates, not the
ordering of repetitions. Artifact classifications are build diagnostics;
missing guest execution remains missing. Canonical IR/BTF/images were not
copied. No whole-image round, new stock-image result or BusyBox run is claimed.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `28b869ad`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
