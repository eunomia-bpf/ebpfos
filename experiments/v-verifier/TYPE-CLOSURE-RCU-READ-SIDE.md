# RCU read-side compiler attempt, 2026-10-07

**This is not a completed closure pilot.** Original-source selection succeeds,
but compilation stops before BPF code generation, stock admission or KVM
execution. Zero functions are newly admitted and zero paired cases run.
The full-window pointer-offset fix is separately completed in
[its report](TYPE-CLOSURE-DYNPTR-ACCESS.md).

## Selected source and actual closure

The smallest selected enter/read/exit group is `bpf_rcu_read_lock`,
`get_task_cred`, `bpf_rcu_read_unlock` in canonical Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. The LLVM graph has three bodies,
one defined CPU-local storage object (`__preempt_count`) and twelve assembly
sites. Matching frozen BTF supplies the 2,368-byte task and 136-byte cred
layouts. These small IR counts do not establish a small complete callee
closure, and no fixture-created credential is claimed as an owner export.

The compiler diagnostics now print every unsupported source instruction and
its containing function before stopping. The first attempt left eight of twelve sites:
four GS-relative preemption-count updates, two assembly scheduler calls,
one LOCK compare/exchange statement with `.smp_locks` metadata and one `ud2`
trap. Four empty compiler barriers lowered. All unsupported statements retain
their original operands, constraints and source information. No unsupported
body is emitted as BPF.

Native original-IR code generation independently confirms two live
`R_X86_64_PLT32 preempt_schedule_thunk` relocations. The thunk is absent from
the selected IR's C-level direct-call graph. The pinned assembly body saves
registers and calls `preempt_schedule`; the unlock path therefore has a real
scheduler dependency. Native code generation here is a diagnostic: its
object is neither linked to a replacement service nor executed as an oracle.
Discarding this call based only on a private fixture's expected counter
would not compile the source's complete callee closure.

## Outstanding compiler contracts

GS-relative instructions need a real current-CPU storage contract. The
existing lifter deliberately retains them because it cannot obtain that
pointer. Replacing the counter with synthetic fixture state would not prove
the source read-side implementation. Machine-code thunk/callee extraction,
and trap handling remain required. The atomic statement now lowers in the
correct section-before-MC pipeline, as described below.

Separately, a compiled direct call named `bpf_rcu_read_lock` does not establish
the stock verifier's RCU state. Stock scope changes are keyed to special kfunc
IDs. Tag retention and ordinary private allocation bounds do not supply the
source lifetime/publication/reclamation contract. An opaque native RCU
wrapper or renamed call would leave that obligation open.

The attempted pilot consequently has no admitted driver, owner-constructor
closure, protected-pointer execution, reference escape or reclamation result.
This is a compiler failure, not a verifier rejection; class (a)/(b)/(c) counts
are not remeasured. V remains **23 admitted/running functions, eight traced,
42,048 paired cases**. RCU closure coverage remains zero.

## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-rcu-read-side-closure-20261007 \
  --build .build/v-contract-closures --fixture rcu-read-side
```

LLVM 18.1.3; source IR SHA
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Raw archive: `results/v-rcu-read-side-closure-20261007.tar.gz`; SHA `82702fb0c9bfcb7cae931833fa9d91cd41861660b26f51aeacd2a137faf4c093`;
**30 payloads read back and compared**. It retains exact commands and
return codes, original IR, every compiler failure, native diagnostics,
pinned thunk source, closure graph, type layouts and tool sources.
The diagnostic pass produces byte-identical lowered IR for the previously
executed full-window dynptr closure. No verifier/kernel change is made.

## Section-before-MC retry

The pilot had skipped the existing production `u-section-conventions` pass.
Running it before MC interprets the source `.smp_locks` record while retaining
`lock cmpxchgq`. The existing instruction lifter then emits one LLVM
sequentially consistent compare-and-swap, with both the old 64-bit value and
the eight-bit success flag. This repairs the pilot's compiler ordering; no
new atomic operation, function replacement or native import is added.

The complete original three-body selection is retried with this ordering.
**Seven unsupported sites remain**: four GS updates, two scheduler calls
and the trap. Compilation still stops before BPF emission. The original
assembly dependency census now accompanies the C graph and explicitly
records `get_task_cred -> preempt_schedule_thunk` and
`bpf_rcu_read_unlock -> preempt_schedule_thunk` before section lowering.
Native code generation independently retains those dependencies.

Host regression compares original x86 assembly with the lowered IR on
**600,000 atomic inputs with zero differences**, including the exact
aggregate-result metadata shape in `get_task_cred`, both integer widths,
success/failure and old-value returns. All six forms generate BPF. Different
read/write addresses and an unknown clobber remain unsupported and prevent
output. These are compiler diagnostics, with no stock admission or KVM
execution claim. Raw commands, original/section IR, failures and test output
are retained in `results/v-rcu-section-closure-20261007/` and
`results/v-rcu-section-pipeline-tests-20261007/` (or their matching archives).
Coverage and paired KVM totals remain unchanged.
