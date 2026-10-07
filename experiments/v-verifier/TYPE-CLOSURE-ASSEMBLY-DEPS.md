# Assembly callees survive source selection, 2026-10-07

The closure builder now discovers named assembly callees in the original
LLVM module before recursive function extraction. It retains their source
bodies, transitive dependencies and literal symbol references through native
optimization. The old selector omitted a body referenced only by assembly;
its native object had an undefined `hidden_callee`. The regression reproduces
that omission and checks the repaired argument and two-word state on
**200,000 paired host inputs, zero differences**.

The updated original Linux ordered-counter closure passes stock admission
and **2,048 paired four-vCPU KVM cases with zero return or forty-word state
differences**, against original Linux IR run in a separate native guest.
Canonical admission of that exact new object retains the entry, fixture,
`rcu_segcblist_init` and `rcu_segcblist_add_len`. These are repeated inputs
from the existing data pilot: confirmed totals stay **25 accepted/running
functions, eight traced, 44,096 pairs**. This adds no read-side or user-memory
pilot completion.

## Compiler change

`assembly_dependencies.h` supplies the existing LLVM MC decoder as a reusable
C++ library. Actual instruction descriptors distinguish calls and branches
from emitted data. Symbol expressions and labels are copied while their MC
context is alive. Alternative-section calls remain dependencies. Local labels
stay local; register, memory, arithmetic-address and undefined-label transfers
need resolution. This analysis supplies dependency names, not an assembly ABI
or replacement instruction.

`closure_tool.cpp` follows each discovered function body, including its C
callees and storage initializers. Missing bodies stop selection. A non-C
calling convention needs explicit assembly binding: changing C-call metadata
cannot update the registers in a literal caller. The selected literal callees
are retained with `llvm.compiler.used`, so native LLVM optimization cannot
delete an otherwise unused body. Names are ordered deterministically.

The orchestration runs this analysis on the original configured IR before
`llvm-extract`, then asks LLVM to extract those existing definitions. Python
only runs the compiler tools and reads their selection list. Source function
bodies and assembly are not generated or rewritten by this step. The normal
emission path subsequently has to lower every actual source instruction and
admit the whole object under unchanged stock rules and limits.

Incomplete MC parses and unexpanded operands cannot establish absence of
other transfers. Their original assembly remains for instruction lowering to
reject. File-assembly componentization, alternative selection, fault recovery,
typed indirect targets and call-ABI binding remain separate obligations. The
diagnostic `--llvm-only` mode retains the old LLVM projection to show every
compiler failure; the execution recipe uses dependency discovery by default.

## Read-side and transfer retries

Original-module selection now reports the actual missing machine body:

```text
missing assembly callee body: get_task_cred -> preempt_schedule_thunk
missing assembly callee body: _copy_from_user -> rep_movs_alternative
```

The separate diagnostic projections retain all source instructions. The
ordinary RCU group still has seven unsupported assembly sites and native
thunk relocations. The smaller SRCU pair has no discovered machine callee,
but its two GS-relative increments still need genuine current-CPU storage
and source owner/context construction. Its full memory barriers remain.
The user-transfer group retains eleven unsupported sites and all fault and
access-state obligations. Native scalar zero-fill expansion removes the
generated `memset` libcall while retaining the real alternative callee.
None of these three attempts emits an admitted driver or executes in KVM.

The source-contract orchestration records the original-module dependency
attempt independently of its diagnostic LLVM projection. Successful name
selection is not reported as complete machine decoding or a completed owner
closure. The large SRCU construction inventory remains in
[the preceding report](TYPE-CLOSURE-RCU-FENCES.md).

## Verification

Eight successful compiler selections cover a hidden body and transitive C
callee, PLT references, named jumps, alternative sections, Intel syntax,
partial parsing, local labels and data that merely contains the word `call`.
Six failures retain no new output: missing body, indirect call, indirect jump,
offset entry, undefined temporary label and incompatible calling convention.
Repeat selection is byte-identical. The native argument/state comparison
uses complete original fixture IR independently of the selector.

The refactored inventory is byte-identical to the previous executable for
its sixteen-case fixture and all three original Linux projections. These
host/compiler checks add no configured-source admission or KVM credit.

The real KVM regression uses the original source initializer and count-update
exports to construct all semantic fields, preserves both source bodies as
named subprograms and compares forty-word states. Both stock loads process
**361 instructions at the unchanged 1,000,000 limit**, with 21 total/peak
states. The final selector's source IR, BTF header and graph are byte-identical
to that run and the earlier ordered-counter pilot. The new final object is
separately identified; no final-object byte equality is claimed.

## Reproduction and identities

```sh
python3 experiments/v-verifier/test_assembly_closure.py \
  --tool .build/v-assembly-closure/closure-tool \
  --previous-tool .build/v-rcu-ordered-count-barriers/closure-tool \
  --out results/v-assembly-closure-20261007/final-unit
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-ordered-count-machinedeps-20261007 \
  --build .build/v-rcu-ordered-count-machinedeps \
  --fixture rcu-ordered-count --retain-members --hardware-fences \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

LLVM 18.1.3, Linux source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`.
Frozen source IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
retained verifier source
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
New object
`05a6baefbf58a8ac94eaa032e05aee7195d5bcb32eab85c5263c12d1fb0b47ac`.

Raw runs preserve the source selections, LLVM projections, compiler versions,
actual failures, native objects and comparisons, complete guest output and
stock logs. Archive readback is recorded under `results/` below.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-assembly-closure-20261007.tar.gz` | 281 | `726e76c98a57b329e75e04d849f704be43b9195ffe5cc9d2fc78783767d2c16e` |
| `v-rcu-machinedeps-20261007.tar.gz` | 39 | `24372a55598199dca35fe4a2c346b1d00e8cdbdc821e75200c17052287ff3d14` |
| `v-srcu-machinedeps-20261007.tar.gz` | 46 | `3f004325069c1ee4ed9dada7b8987905ea21702eeba8bf26ae75ac0b9a24f39d` |
| `v-user-machinedeps-20261007.tar.gz` | 53 | `f6d8244e9cc921b08c45dc482141877093de8c6345ffb32d9711d2bf1bb436db` |
| `v-rcu-ordered-count-machinedeps-20261007.tar.gz` | 58 | `12e4820b883693b8a01b3319f05557fddc5c4f62775c56a975bc9dad06fbc567` |
| `v-rcu-ordered-count-machinedeps-canonical-20261007.tar.gz` | 9 | `caae305a3ab8a0a2f6400c9d6c3c390a8d369f920a981128d5323c65e13682e5` |

Every payload was read back and compared with its raw file. The record is
`results/v-assembly-deps-archives-20261007.json`.
