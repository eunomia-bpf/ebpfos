# Process versions that read actual VMA fields, 2026-10-16

Two capability-free UID1000 BusyBox-launched process groups now use a
verified memory policy that reads the real VMA, while all272 functions of
the selected RT ready set remain linked. Separate native/compiled KVM guests
pass and restore all272 shared bindings, including230 scheduler functions.
Raw: `results/pp-field-20261016-03/`; [shared runtime](../../archive/experiments/pp-process-versions/field-data/shared-runtime.csv),
[field checks](../../archive/experiments/pp-process-versions/field-data/field-cases.csv), [costs](../../archive/experiments/pp-process-versions/field-data/field-costs.csv).

The intentional third policy reads `vm_flags`: permit64-KiB-aligned splits
of shared mappings, and refuse splits of private mappings. Original-source
denial and intentional unconditional allowance remain the other versions.
The native oracle and compiled third version use the same small C body.
Each VMA captures its prepared immutable view at creation; process updates
replace its operations under the existing mm locking protocol. The underlying
file, page cache, fault operations and other kernel components stay shared.

Unlike the preceding address-only variant, the VMA pointer remains typed.
libbpf emits its complete native record declaration; the compiled global
has the existing checked trusted/nullable argument contract. Its one field
load is at offset32. Independent verification processes18 instructions;
RT checks the complete native argument layout before publishing the view.
There are no policy helpers, kfuncs, writes or BPF execution-context needs.
The null loader call establishes no actual VMA execution by itself; the
subsequent ordinary Linux `__split_vma` calls supply real locked VMAs.

| Additional field-policy check, per guest | Result |
|---|---:|
| Concurrent process groups / versions | 2 / 3 |
| Real split decisions | 24 passed |
| Shared-alias / private COW checks | 12 / 12 passed |
| Timed callback calls | 3,145,728 |
| Errors | 0 |

At every completed test step the groups select different versions. Both
address alignments and mapping kinds are tested for every version. Private
writes remain private; shared writes reach the alias and are restored before
unmap. These checks follow the retained six-phase and four-thread concurrent
update workloads:96 updates,776 requests,392 settled checks,384 racing checks,
and64MiB of alias reads pass per guest.128 race results per guest match both
versions and remain ambiguous. [Outcomes](../../archive/experiments/pp-process-versions/field-data/field-outcomes.csv),
[concurrent outcomes](../../archive/experiments/pp-process-versions/field-data/three-outcomes.csv). Earlier object/fork
regressions outside these workloads are not rerun or credited here.

The third policy's callback-plus-loop medians are:

| Mapping / address | Native ns/call | Compiled ns/call |
|---|---:|---:|
| Private / unaligned | 4.551 | 2.744 |
| Private / aligned | 3.369 | 2.734 |
| Shared / unaligned | 3.359 | 2.734 |
| Shared / aligned | 3.369 | 3.057 |

Each cell uses256 windows of1,024 calls, one resident copy per version.
These are window averages, including the loop, not syscall latency,
individual-call tails or a causal speedup. Other lanes can run guests on
the shared host. Full window tails remain in the CSV; the largest third-policy
compiled window average is52.130ns/call. Selection, publication and locking
precede the measured loop. The60-byte ordinary caller prefix through its
existing indirect callback call is byte-identical to the previous image:
no additional version selector, manager call or accounting instruction.
The field/null/alignment tests belong to the policy body itself.

The separate [contract KVM](../../archive/experiments/pp-process-versions/field-data/field-controls.csv), raw
`results/pp-field-controls-20261016-01/`, admits the valid policy but rejects
a forged address at4 processed instructions and an unchecked nullable
dereference at6. A shortened same-name VMA record verifies at23 instructions,
then RT refuses publication with `EPROTOTYPE`. It is never installed. This
distinguishes verifier memory safety from the native caller's full-layout
contract. The first report expected different verifier wording; its assertion
and source remain retained before the corrected extraction.

Preparation also exposes a real registration dependency. P retired the
borrowed callback aggregate; the first image preparation stops. Using its
surviving aggregate with the old BTF then boots, but native registration
returns-22:118 of272 shared loads refuse and compiled PP never starts.
The corrected C++ metadata tool appends missing original function closures
through libbpf split deduplication. Seven original FUNCs add16 records; the
view service adds6 more. All74,648 old records remain identical in the seed,
including24,678 FUNCs. Final linking changes four old DATASEC coordinates and
adds9 storage records. Both final guests register7,374 native IDs with
return0. All272 selected executable sections, source-write tables and native
IDs remain identical after rebase. [Image types](../../archive/experiments/pp-process-versions/field-data/image-types.csv),
[rebase](../../archive/experiments/pp-process-versions/field-data/rebase.csv), [registration](../../archive/experiments/pp-process-versions/field-data/field-native-registry.csv),
[host controls](../../archive/experiments/pp-process-versions/field-data/btf-controls.csv), [all nine attempts](../../archive/experiments/pp-process-versions/field-data/attempts.csv).

Final image raw: `results/pp-field-image-20261016-03/`; original aggregate
retained once at `results/pp-field-image-20261016-02/native-machine.o.gz`.
The six RT service inputs equal the preceding PP image. Actual tools are
Clang/LLVM/LLD18.1.3, GCC13.3 and the existing kernel verifier/JIT in Linux7.1.8
with its inherited2,048-subprogram and million-instruction limits. No verifier
rule, JIT, budget or kernel source changes; no whole-image compiler batch.
37 compiled BusyBox workload blocks match the separate native output and
2,062 shared-entry byte checks pass. Installed functions are not individual
execution counts, and this selected272 cohort does not claim later RT arrivals.

The extracts reproduce with `field_report.py`, `field_controls_report.py`
and `integrated_image_report.py` using the cited final raw directories.
All15 preceding integration CSVs also reproduce unchanged. Native VMA
attachment/rebinding remain experimental. General task-entry/direct-call
routing, larger component graphs, suspended-stack draining and layout
migration remain open; no full per-task kernel or new global coverage claim.

After evidence commit `b73c14d77` was pushed, all nine owned build trees
were removed: 2,184,769,536 allocated bytes (2083.6MiB), with no
live process references. [Retirement](../../archive/experiments/pp-process-versions/field-data/build-retirement.csv) records
the deletion; exact compressed images, inputs and raw failures remain. Borrowed
builds were untouched.
