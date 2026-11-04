# WK: joined compiler checkpoint and emitted-call obligations

Raw: `results/wk-20261011T210138Z/compiler-checkpoint-readback/`, with the parent's compressed `compilation-only.jsonl.gz`, `compiler-checkpoint.json.gz`, source/final inventories and emitted-call table. [231-row CSV](wk-20261011T210138Z-compiler-checkpoint.csv), **25,791 bytes**. The host readback joins actual original names, streams the prior original table, reproduces all terminal counts and cause ordering, and checks the final graph against the source-edge/emitted-edge union. It launches no compiler or KVM guest. The [production checkpoint/CSV](wk-20261011T210138Z.md) is already pushed; current admission and closure remain pending.

All **21,483 units** have terminal compilation records: **17,643/20,965 originals** and **442/518 auxiliaries** emit, leaving **3,322 original** compiler failures. Versus `175901Z`, original compilation gains **five**, loses **zero**. The generated UUID specialization bodies both emit 247 instructions; their four original callers also emit. Generated helpers remain outside the original denominator, and none of these emissions supplies an admission verdict.

| Newly compiled original | Instructions | Previous compiler stop | Remaining source-emission reach |
|---|---:|---|---|
| `__const_udelay` | 20 | unlowered `MUL32r` | 1,017 uncompiled members, external and indirect obligations |
| `account_system_time` | 46 | segmented `ADD64mr` CPU/context binding | two members, all compiled; no external/indirect edges |
| `alt_reloc_selftest` | 1 | `CALL64pcrel32` scalar C ABI | one compiled member; no external/indirect edges |
| `arch_prctl_spec_ctrl_set` | 209 | `CALL64pcrel32` scalar C ABI | 1,019 uncompiled members, external and indirect obligations |
| `copy_from_kernel_nofault` | 91 | incoming register state unbound by caller ABI | three members, all compiled; no external/indirect edges |

These are host compiler and source-graph facts. Even the three complete source-emission reaches still require actual load preparation and named global-body checks. No placeholder callee, isolated-rule gain or admission recovery is inferred.

Normalized compiler causes rank independently of idiom sets: unresolved indirect targets **2,189**; inline assembly `TRAP` **306**, `STAC` **150**, typed CPU/context binding **101**, `RDMSR` exception recovery **97**, `CLI` **86**, `CALL64pcrel32` scalar ABI **68**, `WRMSR` exception recovery **62**. The CSV retains all 46 cause rows, including backend stack/ABI failures, plus an explicit **unimplemented opcode: 0** row. These compiler causes partition the 3,322 nonemitting originals; they are not current verifier causes.

Source **dependency not compiled** affects **12,522 compiled original roots**. Ranked overlapping blockers are `_copy_from_user` **12,304**, APIC read binding **12,277**, APIC write binding **12,276**, `bpf_local_irq_restore` and `bpf_local_irq_save` **12,274 each**, then `__mod_zone_page_state` **12,273**. This source reach is separate from a loader verdict and cannot be subtracted from the preceding run's final per-body dependency count. The CSV retains the first fifteen blockers and their body/binding states.

The new scan retains **182 late emitted-call edges** on **92 rows**: **89 originals and three callback auxiliaries**. Ninety rows add each of `bpf_local_irq_save` and `bpf_local_irq_restore`; one adds `write_ibpb`, and one adds `strlen`. Every final callee set equals its prepared source set union the actual emitted-call set; no original edge, indirect count or assembly count is removed. These edges come from actual unresolved direct BPF-call relocations, not guessed targets. Original-source reach alone would miss compiler-introduced obligations; the existing per-function lesson records this toolchain fact.

P9's setup/compile/scan snapshot is **2,101.905 seconds (35.03 minutes)**, before checkpoint calculation, load preparation, KVM and final publication/retention. Changed reached lowering inputs reevaluate **21,483 terminal records**; exact stage reuse includes **16,332 codegen hits / 1,843 fresh codegen stages**, **21,195 idiom-stage hits** and **19,229 type-stage hits**. Canonical IR/source BTF and the verifier image/full BTF match the prior run, as the [startup analysis](wk-20261011T210138Z-start.md) records. This incomplete phase clock is neither completed incremental latency nor an isolated P9 speedup.

Compressed control, selected previous/current rows, late edges, gain reach and checkpoint metadata retain the readback. Canonical IR/BTF/images remain in place. Analysis and CSV are pushed before retiring the private observer helper; the active watcher, real callee objects and load intermediates remain until complete publication and audit.
