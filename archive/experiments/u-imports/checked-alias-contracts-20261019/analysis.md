# Checked object requirements through source aliases

Both U regressions in WK's October 19 prefix recover in a matched four-load
KVM comparison: `lapic_timer_broadcast` and `nmi_raise_cpu_backtrace`,
**0 → 2 own-body and complete-load admissions, lost 0**.
[Verdicts](verdicts.csv), [counts](counts.csv).
Containing WK acceptance is pending; this is neither a whole-image result nor
execution of either original IPI-sending function. No entry replacement or
performance gain is claimed.

The compiler compared the call's import metadata node with the declaration's
node by identity. The source alias `__ebpfos_bound_apic_call_send_IPI_mask`
and the declaration `__SCT__apic_call_send_IPI_mask` retain different source
names but the same checked native function and prototype. That comparison
discarded the native consumer's object requirement and left the compiled
input with its inferred untrusted read interface. Both old bodies rejected
at instruction 9: `R1 must be referenced or trusted`.

The generic forwarding analysis now uses the existing `checkedNativeCall`
resolver at both consumer-discovery sites. It checks the real direct-call
ABI and the native target/function/prototype key; inconsistent call metadata
remains authoritative and rejects. The repair adds the consumer's ordinary
checked object requirement to the compiled interface. Every caller must
satisfy it. Source aliases remain intact. No loaded pointer, field phase,
nullability invariant, lifetime or write authority is inferred.

Both original instruction bodies and all four authority tables are unchanged.
The existing NULL-use checks remain. The generated load callers now pass the
actual current task's embedded CPU mask with its typed pointer, rather than
byte memory. Complete load objects grow from 12 to 14 BPF instructions;
the verifier processes 10 before rejection and 11 after repair. Original
source check sites added 0. Production annotations added **0**, existing
total **1**. The new host fixture has three test-only BTF annotations.

Seven paired host cases cover aliases, missing metadata recovered from the
existing call attribute, wrong target/function/prototype, empty source and
wrong identifier width. Each arm passes 28 checks, preserves every source
body, and keeps an explicit untrusted source input untrusted. Existing suites
pass 130 forwarding, 40 object-input and seven fixed-point checks.
[Controls](controls.csv). The final baseline and candidate use the same
compiler source and flags, with only the forwarding repair reversed in the
baseline. The earlier frozen-WK comparison also recovered both bodies and
is retained separately under `initial-regressions/`.

A separate read-only representative compares native Linux affinity/popcount
against compiled forwarding to the original registered `bpf_cpumask_weight`
on the real `__cpu_active_mask`. All **2,048 complete 96-byte records** agree,
covering 22,528 query/skip calls, nullable source branches and unsigned wrap.
[Differential](differential.csv). The native API accepts a read-only input;
this checks representative source behavior, not the recovered trusted-input
contract or either IPI function's hardware effects.

There are five KVM boots: the initial and matched four-load comparisons,
the separate native differential, the initial compiled differential that
could not discover BTF without sysfs, and its successful sysfs-mounted retry.
The native records are reused byte-for-byte for that retry. Host failures
also retain the non-PIC static libbpf link, a duplicated diagnostic header,
C/C++ NULL typing, missing static Zstandard dependencies and an unused host
query definition. None supplies an admission or execution verdict.

LLVM is **18.1.3 / BPFv4**. Admission and compiled execution use L1 Linux
**7.1.8 #6**, image `aa8331b8475b`, with the approved extensions and inherited
2,048-subprogram allowance (upstream 256); the instruction budget remains
1,000,000. The separate native oracle is Linux **7.1.8 #10**. These are not
claims of admission on an unmodified upstream verifier.
[Actual inputs](identities.csv). No verifier, JIT, image, budget, KOperation
or source annotation changes. No whole-image batch or canonical IR/BTF/image
copy. Raw compressed output and consumed compiler sources/binaries are under
`results/u-const-forwarding-20261019/`.

The next largest U class remains real kernel storage. The active WK prefix
has core printk failures for `console_locked`, `console_may_schedule` and
`early_nbcon_pcpu_emergency_nesting`; its `phys_base` refusals have the
separately published [automatic storage repair](../../../../experiments/u-imports/automatic-storage-20261019/analysis.md).
Field nullability tables and phase/lifetime obligations remain open; this
argument repair supplies no new field-read fact.
