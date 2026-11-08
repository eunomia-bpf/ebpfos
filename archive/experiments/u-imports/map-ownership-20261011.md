# U: restore component map admission

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Populate private internal maps without libbpf's optional live userspace mapping | **3 focused recoveries:** unchanged complete WK objects `rdinit_setup`, `init_setup`, `rootwait_setup`, including independently checked globals. **393 comparable WK map-ownership losses screened; full recovery pending WK.** | **1,024/1,024** private `.data`, `.bss`, `.rodata` initialization/update records match original source in separate native Linux and component KVM guests, four CPUs. |

Raw: `results/u-map-ownership-20261011/`, compressed. The `paired/` replay
uses WK's exact cached loader, complete ELF objects, authority table and
`094d11884` guest image (`2c01257669ea…`); the candidate uses identical
libbpf and authority objects. Only the loader changes. Old: `-EBUSY`,
`map is exclusively owned by another BPF program`; new: admit, 47/43/21
loaded instructions and 2/2/3 global functions. Budgets, exclusive ownership,
field grants and stored-value checks are unchanged. The loader clears
`BPF_F_MMAPABLE` only on internal maps in component mode; initialization and
rodata freeze still occur. External maps and ordinary loads retain their flags.

The differential exercises ordinary private globals, not a replacement for
Linux object or per-CPU storage. Its source is compiled through the LLVM
pipeline, with a real independently checked global. No canonical boot-setup
body is executed. The first baseline attempt accidentally restored a build
log rather than a binary; its shell failures remain in the root raw folder.
`paired/` restores the content-addressed ELF loader and corrects the attempt.
The existing loader's stale `errno=22` on successful loads is not a rejection.

Extracts: [every paired verdict](map-ownership-20261011-verdicts.csv),
[all differential records](map-ownership-20261011-differential.csv),
[counts and failed attempt](map-ownership-20261011-summary.csv).
Annotations added: **0**. WK alone measures the whole-image result.

Original U regressions: **12/14 already admitted in completed WK `020934Z`**;
those twelve were not loaded again. A four-load paired KVM replay of the two
remaining, byte-identical complete objects is retained under
`results/u-map-ownership-20261011/regressions/`. `init_cea_offsets` changes from
`-EBUSY` before verification to `-EINVAL`, 98 processed instructions;
`nr_processes` rejects unchanged, 99. Both now report `math between map_value
pointer and register with unbounded min value is not allowed` at instructions
139/140. These cached bodies still add scalar CPU offsets to a map template;
this is not an original-layout CPU producer. No offset clamp, NULL check,
instance-array substitution or permission change was introduced. **Neither
remaining regression is recovered.** [All 16 evidence rows, including WK's
twelve admissions](map-ownership-20261011-regressions.csv). The earlier 1,024
private-map differential remains the representative test for this loader rule;
the two kernel bodies were not executed.
