# SC call barriers, current priorities

WK `032234` graph, ranked with M2's existing SCC tool against the frozen
**1,928 CORE.md members / 21,462 historical image roots**. Each root counts
once; sets overlap. These are source dependency counts, not admissions or
an estimate of gain. WK's admission denominator remains 20,965 originals.

| Binding / value source | CORE roots blocked | Image roots blocked |
| --- | ---: | ---: |
| `__const_udelay` / `delay_fn` | 1586 | 14894 |
| `__SCK__apic_call_read` | 1584 | 14893 |
| `struct clocksource.read` | 1583 | 14884 |
| `struct fwnode_operations.get_parent` | 1582 | 14871 |
| `struct fwnode_operations.put` | 1582 | 14864 |
| `struct pmu.pmu_enable` | 1581 | 14859 |
| `struct pmu.pmu_disable` | 1581 | 14858 |
| `__SCK__apic_call_write` | 1577 | 14874 |

Regressions first: completed WK loses four SC admissions/closures,
`use_tsc_delay`, `use_tpause_delay`, `use_mwaitx_delay`, `read_current_timer`.
They now stop at missing callable BTF before checking their bodies. Both delay
slots retain their targets/readers/writers but become open and unencoded;
restoring encoding requires the missing assembly effects, not suppressing them.
[Readback and named CSV](WK-032234-READBACK-20261012.md).

The [scoped control repair/CSV](PROTECTED-CONTROL-SCHEMA-20261012.md) retains a
zero-gain coverage candidate rather than publishing it. WK `082200` already
lifts the INT3 selftest writer; its caller remains unavailable at INT3.
An outstanding P producer is the resumed pointer-argument relation through
the saved exception frame. The [native-address readback/CSV](NATIVE-ADDRESS-EXPOSURE-20261012.md)
also confirms generated lookup entries for both slots and APIC keys; native
nonescape needs their reader/writer flows too. Binding discovery must retain
module assembly until its source effects are indexed; extraction’s later
deletion is not a proof.

Then APIC read/write under the coordinator's assignment, followed by clock
read. Last completed WK's **compiled** blocker counts are APIC read **12,896**,
`__const_udelay` **12,892**, APIC write **12,877**, and
`ktime_get_with_offset` **12,867**. These overlapping counts differ from the
source table. APIC's boot targets are present; unknown updates/writes and NULL
remain. Firmware, PMU and generated BPF-program callable fields stay open.

[APIC authority repair/CSV](APIC-WRITER-AUTHORITY-20261012.md) recovers 15
missing declarations through optimized pointer cell `apic`. The remaining
scoped writers are `restore_override_callbacks` for read/write and
`__static_call_update` for the shared key function field. Raw/map/fixed-memory
paths still need enforced coverage before authority absence excludes them;
the setter's authority cannot close unresolved key-object domains. WK `082200`
completed at 17,932 compiled / 3,176 admitted / 2,866 closed, with no new
admission losses; read/write now block 12,896 / 12,877 compiled closures.

[Fixed-memory repair/CSV](FIXED-MEMORY-AUTHORITY-20261012.md) closes the
observed fixed-global typed-erasure hole: three unsafe KVM admissions now
reject, seven controls preserve their verdicts. No unsafe program executes.
Kernel `7939ca97abd7` is pushed; the verified generic image is offered to WK
at its normal boundary. Raw/map coverage and the setter's unresolved key
domains remain; no APIC closure or original admission gain is claimed.

[Full saved authority readback/CSV](APIC-AUTHORITY-LEDGER-20261012.md) confirms
the same two writers across WK `115821`'s 133,587 grants / 5,823 functions:
`restore_override_callbacks` owns APIC read/write; `__static_call_update` owns
the shared key function field. No grants name the override read/write or
tracepoint/dispatcher key-pointer fields. These absences remain conditional
on write-path coverage; the query neither suppresses unknown effects nor
closes the setter's key domain. Native IDs were resolved from this run's ELF,
not carried from the older scoped image. No compiler, guest or gain.

[Binding-body evidence repair/CSV](BINDING-BODY-EVIDENCE-20261012.md) corrects
M2's false qualification of declarations and unverified binding helpers.
Candidate edges remain; a real entry body and same-program auxiliary admission
receipts are required. Host controls pass, no original admissions or APIC
closure are claimed. WK remains the sole full-run authority.

[Key-mutation repair/CSV](KEY-MUTATIONS-20261012.md) records atomic and byte-write
producers inside static keys before trusting an initial-only set. Twenty host
controls correct seven omitted target unions and thirteen false complete sets;
four saved source bodies retain identical discovery IR. Original gains are zero;
APIC authority coverage and unknown updates remain open for WK.

Unknown source writers also need attribution before these binding sets can
close. Rank their own source reach, rather than their number of stores:

| Source writer | Retained writes | CORE reach | Image reach |
| --- | ---: | ---: | ---: |
| `put_dec_trunc8` | 4 | 1606 | 14888 |
| `widen_string` | 3 | 1606 | 14880 |
| `string_nocheck` | 1 | 1605 | 14879 |
| `put_dec_full8` | 4 | 1602 | 14884 |
| `number` | 9 | 1600 | 14874 |
| `desc_read` | 2 | 1588 | 14872 |
| `delay_loop` | 1 | 1587 | 14899 |
| `__mod_zone_page_state` | 1 | 1586 | 14862 |

Formatting/output storage now leads the writer work order. These counts do
not estimate admission gains: any remaining unattributed write can still
modify a binding outside the writer's own closure. No source effect is dropped.
The current extract retains 8,338 writer/reason groups totaling 23,255 writes.
Both decimal writers again retain four unknown writes in this preparation.

The earlier `032234` compilation checkpoint had fourteen emission losses with
zero prior admitted/closed bodies. Its partial counts did not predict the four
different admission losses now identified by the completed comparison.
[WK named checkpoint/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-compiler-context-readback.md).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Refresh saved call/writer ranking with M2's existing tool | 0; reporter only | Four forward checks and nine independent reverse-writer checks pass; no new guest |
| Descriptor NULL-edge candidate, withdrawn | None measured; actual stores unchanged | Eleven-body paired host analysis agrees; no KVM |
| Retain protected CALL inputs and callee effects | WK pending; no admission claimed | Three actual bodies: six inputs recovered, two duplicate writers removed, six callee stores unchanged; [analysis/CSV](PROTECTED-CALL-EFFECTS-20261012.md) |
| Record native fields behind unresolved key updates | 0; diagnostic only | Four sites retain their key sets/reasons and name two native fields; three bodies unchanged; [analysis/CSV](UPDATE-KEY-FIELDS-20261012.md) |
| Refresh completed `032234` priorities and audit delay regressions | 0; no compiler change | Four forward and fourteen reverse checks; saved verdict/slot comparison; [analysis/CSV](WK-032234-READBACK-20261012.md) |

The current 2,227 call groups contain 3,565 unresolved sites and 374 incomplete
static bindings. WK's unresolved-call barrier stops 2,206 originals; four SC
admission/closure losses remain. [WK analysis/CSV](../../docs/history/wk-runs/wk-20261012T032234Z.md).

[Call groups](priority-032234-20261012.csv),
[writer groups](writer-priority-032234-20261012.csv),
[independent checks](priority-032234-checks-20261012.csv).
Raw `results/sc-wk-032234-readback-20261012T084031Z.tar.gz` retains the readers,
checks and receipts. Saved WK/M2 reports were read; no compiler or guest ran.
