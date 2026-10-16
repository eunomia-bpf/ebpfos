# Binary result integration

The generic late LLVM rule changes one comparison in the retained linked
scheduler object. It removes two static instructions and five JIT bytes from
`raw_spin_rq_trylock`; nothing else in a source body changes. This is the
product integration of an already measured question, following the instruction
to stop timing studies. There is no new per-call cost estimate.

## Exact change

After other final cleanups, find `icmp ne %call,0` where the integer CallInst
already has exactly the LLVM range[0,2). Replace the comparison with
`trunc %call to i1`. The function name, native target, effects, call count,
range and all other uses remain. For every defined result allowed by the
original range,0 and1, the two expressions agree. Both propagate poison;
there is no new branch on poison. No range is inferred from a symbol or an
observed run. Other ranges/operands/targets stay unchanged.

Before, the JIT returns a Boolean using `mov $1,%eax; test %r13d,%r13d;
jne ...; xor %eax,%eax`. After, it uses `and $1,%r13d; mov %r13d,%eax`.
Native uses `test %eax,%eax; setne %al`. The static conversion becomes4→2
instructions, equaling native's count. The executed conversion loses one
instruction on true and two on false; these are derived paths, not sampled
instruction events or timings. The guard and source preemption branch stay.

## Whole path and every remaining extra

[instructions.csv](instructions.csv) and [native-instructions.csv](native-instructions.csv)
retain every selected machine instruction, bytes and origin.
[origins.csv](origins.csv) accounts for all39−15=24 remaining static extras:
10 operand/scratch/dummy-result instructions for two existing per-CPU
operations;4 callee-saved register saves/restores;3 inserted NULL-path
instructions (including the unreachable fault instruction);3 materialized
zero-flag instructions;2 argument copies;2 extra JIT entry/padding instructions;
1 saved native result; minus1 native cold-path jump. Frame/return, lock address,
binary conversion, two actual INC/DEC instructions and two source native calls
have equal counts. There are no rbp-relative spills, loop budgets, loop state,
global-data lookup or activation lock in this body. Static counts include
cold paths and do not predict elapsed time.

The actual Linux callees are `_raw_spin_trylock` and
`preempt_schedule_thunk`, reached directly in both forms; their complete native
machine bodies are dumped in the raw output. The matching native whole-image
machine-code dump has **zero direct/tail callers of this retained try-lock
symbol**. Calls in another source configuration do not establish a caller in
this image. [native-caller-census.csv](native-caller-census.csv) records the zero,
with an empty native-callers.csv. No synthetic caller is substituted.

RT's existing switch gives the same native ENDBR/direct-JMP routing prefix,
then the JIT entry; no argument adapter, lookup or lock is added. The actual
prefix and540 entry/JIT records are in [entry-code.csv](entry-code.csv).
This is binding evidence, not an observed try-lock invocation. Previous full
caller readbacks for the large-gap functions remain in
[the machine-path study](../sched-machine-path/analysis.md).

## Controlled scope and validation

Baseline ELF SHA40acec20bf7cbf5f2f0e7b8f19499da29735ba295dd469d02ef653a0cb7e7ae6
is exactly the preceding grouped-initializer result. New ELF SHA
9c9c24ee0e7a36d0e58b64a8cea66252792123dbc292962a697c46a9c1090eff.
Both use the same RT final IR, native ELF/image,372 source-write rows and135
entry sites read in place. LLVM/Clang/LLD18.1.3, CPUv3. Paired final-preparation
plugins differ by only this rule; compiler-sources.tar.gz captures the shared
headers and baseline preparation source. Every other141 non-driver function
matches after direct-call displacement normalization. The cold driver has
map-address relocations; it is not a source-entry activation path.

Whole JIT23344→23339 bytes; BPF slots3563→3562; normal verifier work
43944→43940 processed instructions;143 reachable functions throughout.
Six complete loads across four KVM guests: two ordinary component loads, two
non-sleepable replacement-context loads, two switch copies. All pass with372
writer rows per request. The observer-free BusyBox switch retains135 bindings,
93 logic/42 stubs, one journal, zero errors; active-set growth and new individual
hit counts are both zero. Native-state differentials are not repeated here.

Twelve LLVM eligibility/negative/idempotence controls and26 paired host calls
pass, retaining exactly one call where present. Widths8/32/64 and two consumers
rewrite. Missing range, range admitting2, nonzero-low/signed-wrap/singleton
ranges, equality, non-call operands and native target do not. Host values stay
inside each original range; these are compiler diagnostics, not KVM execution.

Two launch preparation errors preceded the switch: a reused filename named
an absent object, then the partial guest directory already existed. Both stop
before boot, are retained compressed, and count as no KVM result. The corrected
runner uses binary.o and a fresh switch-final directory.

## Limits and latest table

The image binary still compares subprogram count to2048 at0xffffffff8151c602;
upstream parent is256. We change neither that historical limit nor any check,
contract or budget.143<256 is not a replay on a coherent256-cap image.
All these loads are diagnostic; full827-module stock-limit admission remains
open. [verifier-limit.csv](verifier-limit.csv) preserves the instruction.

WK's completed000746Z table reports778 compiled/253 own-admitted/83 closed
of827. This try-lock is compiled but not checked: fixed memory cannot erase
typed write authority. [latest-WK.csv](latest-WK.csv) retains the exact refusal.
No bypass is added. RT's whole827 object separately stops at real-global
allocation lowering; this143-function retained component is not that object.

Raw output is `results/proto-sched-binary-result-lowering-20261016-01/`:
compressed load/verifier/JIT outputs, full native-machine dump, compiler sources,
controls and switch journal. Build/work files are packed after all readers exit;
raw retirement follows only after this analysis and extracts are pushed.

Published raw output has now been retired after push and a zero-reader check;
[retirement record](cleanup.md) retains the exact byte/file totals. The committed
instruction, admission, switch and control tables remain available.
