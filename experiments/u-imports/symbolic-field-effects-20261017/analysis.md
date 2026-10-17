# Symbolic assembly data operands in field proofs

**Replaceable-in-place gain 0; scheduler linked in place 271/827, new 0.**
One generic source-effect rule removes 2,503 false writer obligations across
2,234 retained Linux bodies. It restores 14 sequential field values in six
real constructors, including wait-entry self-links. These are source-proof
results, not checked field invariants or original-function admissions.
The independent WK board is captured with its source/residency limits in raw;
this batch adds no original entry, cost or per-process/agent measurement.

## Generic rule

The preceding normal-return rule correctly refuses unknown assembly control.
Its instruction encoder also refused a read-only instruction merely because
its data address contained a symbol relocation. This conservatively opened
constructor returns and every field's writer graph for pure symbol/GS reads.
A relocation in an instruction's data operand does not itself assign memory
or change the opcode. It needs an operand proof, not a symbol-name exception.

The source-only MC streamer now accepts one trailing, whole 32/64-bit
immediate/displacement fixup with the target backend's ordinary data/PC-relative
layout. Its decoded placeholder must consume the complete instruction and
match the original MC opcode. Only that operand field remains symbolic; the
encoder's operand layout and exact opcode check establish the effect for its
values. No sampled relocation values are promoted to a universal proof.
The normal complete-stream decoder still rejects stores, calls, branches,
returns, traps, unmodeled effects and stack-pointer definitions. Narrow,
nontrailing/multiple or otherwise unknown fixups remain unresolved.

All inherited literal-byte, explicit-relocation, layout, alternate-section
and exception-continuation refusals remain. An unbounded assembly store still
cannot close control: it may overwrite a return slot without changing RSP.
No instruction is rewritten. The source stream keeps placeholder bytes
separate from the concrete instruction inventory, which remains empty.
Default concrete MC/KOperation encoding is unchanged and still rejects
symbolic reads as well as calls. There is no new KOperation, runtime check,
verifier extension or budget change.

## Retained source comparison

The tools use identical preserved source and runtime358 native BTF/ELF.
All 13 before tables match the preceding published after hashes. This is
read-only metadata over 21,046 bodies, not a whole-image compilation,
admission or live-link batch.

- **2,503** previously unmodeled assembly observations disappear, across
  **2,234** functions; the corresponding 2,503 positive value-effect witnesses
  are added. Every earlier positive effect witness remains.
- Unknown writer effects fall **85,263→82,760**. Unresolved scalar spans stay
  22,594; all 3,812 scalar-field graphs remain open.
- Scheduler: **102** observations across **88** bodies advance through this
  source-proof requirement. This is not a count of fresh verifier admissions.
- Every **173,418** actual writer/initializer observation, ordinary write
  declaration, load authority, source access site and pointer table is
  byte-identical. Field-value and annotation tables change only their shared
  unknown-writer count.
- Of 4,265 direct summaries, 102 regain a normal-return enumeration; **14 regain
  a value**, across `init_wait_entry`, `init_wait_var_entry`,
  `hrtimer_setup_sleeper_on_stack`, `__futex_queue`, `poll_initwait` and
  `inode_bit_waitqueue`. Seven values have source origins, five retain integer
  address classification, one retains unknown origin and one is NULL. None
  gains a nonzero-address fact.
- Of 11,873 mapped results, 219 regain a storage/return summary, but no field
  value changes. Numeric producer results gain **129 bounds**, 3,027→3,156;
  the 629 formal bounds and all actual stored-value maxima stay unchanged.

[Discharged effects](discharged-effects.csv), [all affected functions](functions.csv),
[scheduler effects](scheduler-effects.csv), [direct values](postconditions-changes.csv),
[mapped summaries](construction-changes.csv), [numeric results](numeric-bounds.csv),
[table identities](tables.csv), [preceding identities](preceding-metadata.csv),
[inputs](inputs.csv), [counts](counts.csv).

## Real per-CPU/list family and limits

The Linux source initializes `current_task` to `&init_task`; source writers
include context switching and CPU bring-up. This source readback does not
exhaust unknown integer aliases or assembly/native effects. The matching
field record still has one observed writer, one initializer, two unresolved
value observations and one integer-address classification. It remains
nullable; the existing non-NULL store proposal is not a proven read invariant.
The restored wait-entry self-links likewise supply no initialized/published
phase, concurrent stability or valid pointee by themselves.

The saved original `init_wait_entry` load rejects an incompatible stored
pointee. `init_wait_var_entry` has an unknown reference size;
`common_cpu_up` has a typed-write entry restriction and `__switch_to` has a
storage refusal. The source proof does not remove those independent failures.
Other members not present in the current completed WK prefix are recorded as
such, not treated as missing successes. No original load is rerun.
[Current-task field](current-task-field.csv), [saved family stops](saved-family-stops.csv).
The real `pcpu_create_chunk` retains all seven prior sequential values/six
source guards, unchanged, with alias/lifetime/publication/replacement open.
[Constructor](pcpu-constructor.csv).

Hints remain **inference 0 / Linux annotations 213 / proposals 1**
(135 RCU, 78 per-CPU); accepted read promotions 0. Production annotations
added 0, existing total 1; inserted runtime checks 0. There is no new per-call
instruction to time, but no execution timing is measured. All-writer,
initialization, phase and replacement closure remains required. PoC #1's real
end-to-end field read and PoC #3's complete retry/fault/cleanup experiment remain
open. The saved allocator, zone and printk replacement failures are not rerun;
no original advanced/admitted/lost result is inferred from metadata movement.
`pcpu_next_md_free_region` retains saved own admission with incomplete callee
closure; `pcpu_chunk_refresh_hint` retains its last pointer-offset rejection.
The last scoped `__mod_zone_page_state` compiles the CPU access but rejects a
nullable input before its CPU reload; the complete typed producer binding stays
open. `_prb_read_valid` retains nullable-descriptor arithmetic. These are saved
limits, not fresh verdicts or newly advanced functions.

## Controls and retention

Both compiler arms pass 71 assembly cases: 50 prior cases plus nine symbolic
read/address positives and twelve symbolic/unsupported negatives. Eleven
paired field cases restore five pure-read/address summaries while stores,
transfers, stack changes, literal data and unsupported fixups refuse.
Source IR stays unchanged. The 19 previous normal-return controls still pass,
including early return and return-slot/derived-stack stores.

The source-call/mapped/returned/saved-cell/confinement suites pass
36/67/26/25/34 cases; numeric and attributed-call suites pass 31/15.
The global-cell suite passes 66 cases plus nine integrated all-writer checks,
including symbolic read, direct and unrelated symbolic stores, operand escape
and invalidation after a later NULL writer. Twenty-five field-tool cases pass.
The concrete MC suite still rejects the newly supported symbolic read for
both direct encoding and ordinary concrete streaming. [Controls](controls.csv),
[paired field results](paired-fields.csv).

No new KVM guest, BPF load or source execution runs: this pass only produces
source evidence and no emitted original executable/permission changes.
The earlier native early-return experiment is historical evidence in its
own report, not repeated here. There is no fresh execution, admission,
original-entry or cost claim.

Raw is `results/u-symbolic-field-effects-20261017/`: actual commands, frozen
before/after compiler/header closures, source metadata and controls.
The member-checked `build.tar.gz` retains those tools and generated outputs;
[archive identity](archives.csv). Canonical IR/BTF/image files are borrowed
and absent from the archive. The unchanged earlier 32-name source/authority
packet and differential summary remain under `previous-live-handoff/`;
[hashes](retained-handoff.csv), without new historical execution credit.
After push, retire only owned scratch and preceding already-pushed raw, with
an inventory persisted before deletion; keep current compressed evidence.

After41b4ff8ea reached origin/main, removed the member-checked owned build and
preceding published normal-return raw root: **3,850 files/217,881,925 logical
bytes** (226,496,512 allocated). All3,776 archive members matched; the pushed
SHA was rechecked and inventory persisted before either deletion. Zero U build
trees remain; current compressed source/tools/metadata/controls and unchanged
32-name source handoff stay. [Inventory](retirement.csv).

The raw root `results/u-symbolic-field-effects-20261017/` and its archive are
now **retired**, after this analysis/CSV and the successor product were pushed.
All thirteen after metadata tables survive exactly as the successor's before
tables in `results/u-pointer-word-evidence-20261017/build.tar.gz`; the older
before tables/tool snapshots/logs are not independently available. Committed
analysis/CSV retain their recorded measurements. The unchanged 32-name source,
authority and private-differential-summary packet moved to the successor's
`previous-live-handoff/`; historical live KVM transcripts remain unavailable.
[Successor analysis](../pointer-word-evidence-20261017/analysis.md),
[table equality](../pointer-word-evidence-20261017/preceding-metadata.csv) and
[retirement](../pointer-word-evidence-20261017/retirement.csv).
