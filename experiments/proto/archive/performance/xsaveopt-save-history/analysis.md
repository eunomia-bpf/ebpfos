# XSAVEOPT skipped active state in a reused image

The question was whether XSAVEOPT's writes depend on an earlier restore and
its address, rather than just current register values and the save mask. This
AMD/KVM control observed that dependency: 48 saves into an altered image at
the last restore address retained its overwritten vector slots, despite the
header continuing to mark SSE/AVX state present. Reloading equal register
values caused the selected slots to be written in all 48 matching controls.
The [adjacent CSV](measurements.csv) contains 294 rows, 349,179 bytes.

## Run and setup

`results/px3-xsaveopt-save-history-20261010-01/` contains one real four-vCPU,
512 MiB KVM guest, one module initialization, exit 0, 288 pairs / 576 studied
save instructions, and zero state/register/flag/context failures. Its fifteen
gzip files retain executed sources, frozen build source, build/commands/
disassembly, module, image configuration/compiler, host description, guest
command/console/logs/summary, first audit error and corrected independent audit.
Raw remains retained; the canonical image was read in place.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0, GNU ld 2.42. Module headers were frozen at
`b809cfaaf37b`; QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512`.
Host Linux was `6.8.0-124-generic`. Guest CPU was AuthenticAMD / AMD EPYC 7R12,
with XSAVEOPT advertised, XCR0/supported mask 7, enabled size 832 and AVX
offset/size 576/256. There was no BPF load, verifier call or JIT.

Five aligned, fully mapped 4 KiB pages held original state, the reused seed,
a fresh optimized destination, a fresh reference destination, and a before
snapshot. A kthread bound to CPU 1 used Linux's task-side
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
One IRQ-disabled assembly block captured/saved the original state, restored
initial state from a valid image, prepared/saved the seed with mask 7,
restored that seed with mask 7, applied the chosen history, copied the
optimized destination to its before snapshot, and paired XSAVE64 with
XSAVEOPT64. It restored the valid original image before ordinary C resumed.
No exception table was needed; there was no fault injection or XCR0 change.
The altered seed was never restored after overwriting its vector slots.

The reference XSAVE ran before XSAVEOPT, with no intervening vector-register
writes or restore. The native sequence and disassembly are retained. Original
physical YMM0/MXCSR values were measured rather than assumed. Each history
below had masks 2/4/7, fillers `0x5a`/`0xa5`, and eight trials: 48 pairs/history,
16/mask. Counts exclude 576 original/seed saves and 864 setup/original restores.

## Histories and results

Except history 5, the seed has four known nonzero YMM0 words, MXCSR `0x3f80`,
XSTATE_BV=6 and standard-format XCOMP_BV=0. Vector-slot overwriting uses scalar
stores, affecting just XMM0's 16 saved bytes and YMM0's 16 saved upper bytes,
without changing physical registers or the header. Other vectors and x87
state start in their initial configuration.

| Mode/history | Optimized destination | Register write after restore | XSAVEOPT observed change | Selected vector words |
|---|---|---|---|---|
| 0: Fresh | Separate filler page | None | 264–265 bytes for mask 2/4; 521 for mask 7 | All 48 cases match current registers |
| 1: Intact reuse | Seed, untouched | None | 0 bytes in all 48 | Match original seed; unchanged bytes alone do not reveal writes |
| 2: Overwritten reuse | Seed, four slots overwritten | None | 0 bytes in all 48 | Retain filler despite current nonzero registers and present-state header |
| 3: Equal-value reload | Seed, four slots overwritten | Reload same YMM0 value | 16 bytes for mask 2/4; 32 for mask 7 | All 48 cases match registers in selected slots |
| 4: Changed-value reload | Seed, four slots overwritten | Reload different YMM0 value | 16 bytes for mask 2/4; 32 for mask 7 | All 48 cases match new values in selected slots |
| 5: Initial-state control | Initial seed, four slots overwritten | None | 0 bytes in all 48 | Retain filler; header marks state absent (0) |

All 48 overwritten-reuse cases retained all four filler words and the complete
before image, despite XSTATE_BV=6. This yields 64 selected component-slot
mismatches: 16 SSE-only, 16 AVX-only, and 32 in full-mask cases. These are the
measured answer, not hidden verification failures. The diagnostic image was
not restored to test what those stale words would load. The fresh reference
XSAVE stored the selected current words in every case, including zeros in
the initial-state control.

For equal-value and changed-value reloads, exactly the selected 16/32 altered
bytes differed from their before snapshot; unselected slots kept their
filler. All other seed bytes stayed unchanged. These counts expose repaired
slots, not the total physical write footprint: writes that reproduce the
before value are invisible. Fresh full-mask XSAVE changed 673 filler bytes,
versus 521 for XSAVEOPT because initial x87 payload was omitted in this guest.

Both opcodes retained XCOMP_BV and the 48 reserved header bytes, and all bytes
outside the 832-byte state span, in every case. Fresh destinations retained
filler in unselected XSTATE_BV bits. Every studied save stored the prepared
MXCSR, including all 192 AVX-only saves (96 reference and 96 optimized), unlike
the previous compacted-save control. Fresh filler-header diagnostic images
were never restore inputs. Same-address reuse kept valid standard header
fields, but overwriting present payload violated the software assumption that
the reused state image still represents the last restored state.

Intel describes modified-state reuse as conditional on the prior restore's
privilege, virtualization state, linear address and standard format. Hardware
may conservatively treat unchanged state as modified; MXCSR is saved outside
these optimizations. The equal-value reload result is consistent with that
tracking rather than value equality alone. This guest's omission behavior is
not a prediction for every processor. [Intel SDM volume 1, §§13.6 and 13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

## Checks, diagnostics and limits

All 288 cases retained the prepared four YMM0 words and MXCSR through both
saves, then restored/caller values matched the captured original. Full input
RAX/RDX/address values and flags were retained. CPU 1, owned-FPU task
preemption count 513, IRQ-disabled save windows and returned preemption/IRQ/
page-fault state checks passed. Native result reported failures=0; build
succeeded without warnings and no guest BUG/WARNING was observed.

One clocksource watchdog notice naming CPU 1 occurred at guest time 1.203070,
after the probe result at 1.190765. CSV retains it; no attribution of this
notice to an individual opcode or timing sample is established. The complete
paired window had minimum/median/maximum 540/560/630 ns. It includes original
save, initial/seed restores, seed preparation/save, the 4 KiB before copy,
state snapshots, both studied saves, original restore and clock overhead.
It is not an isolated instruction cost or compiled/native comparison.

The first Python audit passed its per-case checks but its summary used an
incorrect CSV column name, raising `KeyError: 'reference_changed'`. The raw
`audit-first.log.gz` and CSV `audit_notice` retain this failure. The corrected
auditor recomputed the summary from `ref_changed`/`opt_changed` and added
explicit checks of the observed stale-slot/equal-reload controls, then passed
without rerunning the guest. After execution, only a C comment about valid
seed headers and Python reporting/audit code were corrected; the native
instruction sequence is unchanged. The pre-execution source archive remains.

The final audit joins 14,688 raw case records (51 per case), reconstructs the
reference, optimized and before images from thirteen 64-byte chunks each,
recomputes changed-byte counts and bitmaps, and matches all extracted scalar
fields to raw records. It checks matrix coverage, known register/slot values,
header and restoration checks, exit status and gzip integrity. The longest
raw line was 374 characters. CSV has 288 cases, setup/result/CPU/exit, watchdog
notice and audit notice; full bytes remain in compressed raw.

The compiler/OS lesson is that optimized state saving has history and memory
preservation requirements. A successful instruction and present-state header
do not promise fresh payload bytes after the reused image is altered. This
is distinct from initial-state omission in XSAVEC. No verifier extension,
new JIT, product fix, interrupt-side FPU ownership, fault atomicity, supervisor
state, larger layout or eBPF bootstrap was established.
[Lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
