# Remote CPU regression replay

Two focused, fresh four-CPU KVM loads of the actual compiler units from WK
`175901Z`, using its frozen driver, loader and pre-load field-authority table.
L1 is `3fde97bea`, image `2cb639d4f871…`; LLVM is 18.1.3. No compiler rule
changed, no full run launched, and neither rejected body was executed.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Remote CPU destination proof | **0**; `init_cea_offsets` still rejects at instruction 139: `math between map_value pointer and register with unbounded min value is not allowed` (98 processed). | Not executed: rejected. |
| Remote CPU destination proof | **0**; `nr_processes` still rejects at instruction 140: `math between percpu_ptr_ pointer and register with unbounded min value is not allowed` (99 processed). | Not executed: rejected. |

Raw: `results/u-remote-regressions-20261011/`, compressed commands, units,
objects, serial output and complete verifier logs. The adjacent
[CSV](remote-regressions-matching-L1-20261011.csv) records both verdicts and
five source/tool/image/table identities. The source mask limits an offset-table
index; it does not turn a loaded scalar delta into a live remote allocation.
Keep the required producer proof open. Annotations added **0**, total **1**.
