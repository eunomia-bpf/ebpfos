# Retire native jump tables with their displaced readers

## Question

Can an actual compiled syscall dispatcher replace its native body without retaining the old machine jump table's references into displaced instructions?

## Setup

The matching Linux 7.1.8 native/source capture is `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched`, including the published dynamic native-callee storage fix. Its newly extracted source dispatcher and verifier argument helper have already JITed and exported through the production loader. The focused manifest is linked into a separate control input directory using the ordinary `tools.aot.build --link-only` path and the workstream's single KBuild directory.

The first actual link stops at `Live native reference to a replaced instruction: .rodata.x64_sys_call`. The original machine switch table has only an ELF section symbol, consists entirely of code-address relocations, and is read only by the displaced native dispatcher. It has no surviving reader after that body is replaced. This is separate from SECTION's source-section placement work.

## Change

The existing `tools/aot/replace.py` derives table ownership from ELF symbols and relocations. It retires a read-only anonymous table only when every byte belongs to a supported code-address relocation into displaced text, and every allocated reader is displaced too. Named objects, writable or executable storage, TLS, explicitly retained sections, surviving readers, and data containing non-address bytes stay intact. Other live references into displaced instructions still reach the existing link error. No name-specific case, native fallback, runtime check or additional call is introduced.

The rule applies to all tables in each input object. Tests include tables shared by displaced readers and negative cases for surviving code/data, named storage, explicit retention and payload gaps. The ordinary ELF linker consumes the resulting objects; there is no second link pipeline.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Actual source link before change | Stops at the retired dispatcher's switch table | `results/rung1-minimal/dynamic-matched-aot-control-build.log` |
| Private-table unit controls | Pass, including both displaced-only readers and preservation cases | `results/rung1-minimal/native-jump-table-unit.log` |
| Focused link, patch-table and export-error units | Pass | `results/rung1-minimal/native-jump-table-focused-unit.log` |
| Actual source AOT link after change | Completes through Kbuild and objtool | `results/rung1-minimal/native-jump-table-aot-build.log` |
| Native/AOT KVM | BusyBox and virtio stdout and stderr match | `results/rung1-minimal/native-jump-table-aot-kvm/comparison.csv` |

The workload enters the statically linked compiled syscall dispatcher. The selected verifier helper is also linked, but this workload does not establish execution of that helper. The images, actual exported objects, raw guest commands and both output streams remain retained.

## Limits

This is a focused failure-class image, not the complete configuration. It establishes real compiled dispatcher execution during the KVM workloads. Complete configured source compilation and build-time export remain with MEASURE; the full rung 1 AOT image and later ordered rungs are still open. The rule deliberately preserves source-addressable storage and tables with surviving readers; it does not invent translations for live interior instruction pointers.

## Conclusion

The linker was treating the retired machine switch table as live data. Retiring anonymous tables with their displaced readers removes that class, and the actual source dispatcher now runs in a booted AOT control whose outputs match native.
