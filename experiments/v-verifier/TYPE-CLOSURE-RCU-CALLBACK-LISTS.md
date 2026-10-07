# RCU callback-list data closure, 2026-10-07

The complete original `rcu_cblist_init`, `rcu_cblist_enqueue`,
`rcu_cblist_flush_enqueue` and `rcu_cblist_dequeue` group passes stock
admission and runs in four-vCPU KVM. **2,048 paired returns and forty-word
states have zero differences** against original Linux IR run separately in
a native Linux guest. The identical object also passes canonical-image
admission. This establishes private callback-list construction and mutation;
**the RCU read-side pilot remains incomplete**. No callback invocation,
publication, grace period or reclamation is exercised.

## Complete source and driver

The configured Linux LLVM graph has four source bodies, no external or
indirect calls, no source storage and no inline assembly. The transfer
export includes the source's inlined initializer. The driver uses the
frozen BTF layouts: 24-byte `rcu_cblist` and 16-byte `callback_head`.
All four lists and four callback records live in one 176-byte allocation
for the entire operation sequence. Callback functions are NULL payloads
and never invoked.

The source initializer produces list heads, self-addressed tail fields and
lengths. The transfer export first produces every callback `next` field;
enqueue then produces links, tails and lengths. The driver never seeds
those pointer fields by casting or inventing their bytes. The two input
groups transfer a list while either emptying or replacing its source.
Occupancy, insertion order, overwritten destination contents and a later
source enqueue vary. Dequeues exercise empty, last-node and repeated-empty
paths. Each group has 1,024 input seeds; the low five bits select 32
operation sequences and all ten bits vary outer guards. These are 64
structural sequences, not 2,048 distinct structures.

Every case observes pre-transfer and post-transfer head/tail/length,
six dequeue returns, the final four list states, every callback's `next`
and function field, and both allocation guards. List and callback field
observations are volatile. Address normalization only formats observed
identities; it neither validates addresses before source use nor controls
admission. The live scalar fixture return is the input seed. No callback
record is freed or escapes its allocating invocation.
The guard values are ordinary scalar outputs, not independent volatile
observations of guard bytes.

## Compiler behavior and retained failures

Retaining the source exports as separate BPF callees fails the source
initializer's self-link store with the unchanged stock error:
`cannot spill pointers to stack into stack frame of the caller`.
The verifier processes 40 instructions and admits/runs no BPF cases;
the separate native arm completes 2,048 cases.

Ordinary LLVM inlining places all four algorithms and their pointer fields
in the allocating frame. No source algorithm, field layout, return ABI or
pointer store is replaced. Two intermediate drivers still fail with
`cannot return stack pointer to the caller` after 605 instructions: a void
fixture leaves a pointer in the BPF return register, and a constant scalar
return is optimized back to void. A live scalar driver return repairs that
fixture issue. Both failures and their actual driver sources are retained.

The final source-scope census finds 19 non-debug instructions attributed to
the initializer, 23 to enqueue, 37 to transfer and 64 to dequeue. Both stock
loads process **24,116 instructions**, maximum 37 states per instruction,
1,849 total states and 782 peak states, at the unchanged **1,000,000** limit.
Both loaded bodies are `rcu_callback_list_driver` and `callback_fixture`.
No new compiler pass, verifier/kernel change or bytecode rewriting is used.

The unchanged coverage join rejects
`measured source root absent from verified program`: all measured roots
are inlined. The instruction census establishes attribution, not a replay
of a named public export. Consequently **zero confirmed functions are
added**. V remains 23 confirmed accepted/running functions, eight traced
and 42,048 confirmed paired cases; this experiment adds 2,048 diagnostic
pairs. It does not resolve the current-CPU, scheduler or lifetime contracts
in [the read-side attempt](TYPE-CLOSURE-RCU-READ-SIDE.md).

## Reproduction and identities

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-callback-lists-scalar-20261007 \
  --build .build/v-rcu-callback-lists-scalar \
  --fixture rcu-callback-lists --allow-root-inlining \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/m2-busybox-set/load-closure.py \
  --object results/v-rcu-callback-lists-scalar-20261007/closure.o \
  --out results/v-rcu-callback-lists-canonical-20261007 \
  --build .build/v-rcu-callback-lists-canonical
```

Native and eBPF run original configured Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57` IR with LLVM 18.1.3. IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The execution image is Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`;
that image lacks syscall test-run, so it supplies admission only.
Both object copies have SHA256
`d9adf84667fff47a02f24a7d5fc0dfe0c92efc26b3194f27b08b6d016c779f8c`.

Raw logs, commands, selected/final IR, original native oracle, loader,
driver versions, source-scope census and failed coverage join are under
the five `results/v-rcu-callback-lists*-20261007/` directories. Matching
archives and their readback record are listed below.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-rcu-callback-lists-20261007.tar.gz` | 48 | `ab6109ab8ae7bfc432ce568f00348cec36a8f21b9669383d06e368880ccee900` |
| `v-rcu-callback-lists-inline-20261007.tar.gz` | 49 | `2c35a903589ec58f8deebc58a8e02d1093d367555a46ebbafb501874fe870381` |
| `v-rcu-callback-lists-return-20261007.tar.gz` | 49 | `5a34708be05e67ce50153ab34dc65ab05658f0f9482dca8d5529321c3ab7358f` |
| `v-rcu-callback-lists-scalar-20261007.tar.gz` | 55 | `b9561a6e1bc7dc73607919c42bdb82711fbbde763952faba3244cd8a320d81f9` |
| `v-rcu-callback-lists-canonical-20261007.tar.gz` | 9 | `d9ae2d6483c6b23bcbfa9b52afa72032b862df368872c7dfe9327d0b34ebdfb2` |

Every archive payload was read back and compared with its raw file. The
readback record is `results/v-rcu-callback-lists-archives-20261007.json`.
