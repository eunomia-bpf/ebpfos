# BusyBox executed-set compile-in boundary (2026-10-02)

After the workspace restart removed the prior `/tmp` LTO and guest artifacts,
Workstream U used the rebuilt ACPI-enabled matching-image LTO input at pinned kernel
`860ca4a0`, with Clang/LLVM 18.1.3. The saved 1,077-name BusyBox execution
set from `results/m2-busybox-frontier-20261001/executed-frontier.tsv` has
1,071 unique definitions in this image; six names are absent. Compiler pass
revision `c300741f`, the unchanged generated KOperation table, bound-pair
table, and input hashes are recorded under
`results/u-busybox-compilein-20261002/`.

The matching linked IR has 20,774 defined functions. The 1,071 selected
functions reach 2,902 definitions through direct C calls. Across those
closures, 186 direct calls still end at IR declarations: 177 calls to 150
`__SCT__` symbols defined by retained module assembly, and nine calls to
five assembly routines (`__switch_to_asm`, `asm_load_gs_index`, two
`blake2s_compress` routines, and `copy_mc_enhanced_fast_string`). They are
reachable from 795 selected roots. **Zero declaration calls name a same-build
C callee.** The LLVM inventory and row-level audit are `functions.tsv` and
`declaration-calls.tsv`; the five assembly bodies are in the pinned kernel's
`.S` files. This result applies to direct calls in this exact linked IR;
indirect callback targets and native table identity remain separate work.

The unchanged compiler pipeline reran all 1,071 selected functions on the
matching image. It emitted 109 BPF objects, and 22 diagnostic entries passed
the stock verifier in two completed real four-vCPU KVM guest batches running
Linux 7.1.8. First failures: 880 unmapped x86 operation, 69 unmapped inline
assembly, 61 verifier invalid access, 16 verifier pointer type, ten unresolved
external BTF, five backend selection, four BPF call ABI, two builtin memcpy,
and two BPF return ABI. Raw coverage, preflight, compiler logs, guest logs,
and image hashes: `results/u-busybox-compilein-20261002/`. The older 1,077
baseline's 30 passes used a different image and pass revision; it is not a
before/after delta for this rerun.

No compile-in rule was added because this measured set has no unresolved
same-build C direct callee. The remaining declaration calls need assembly
KOperations, and the live native table cases need native-reference semantics.
Verifier admission here is a synthetic load test, not execution or takeover.
Arena compat provides isolation, not verification; runtime `D_L` is unchanged.

A follow-up import audit of the same guest run classified its ten first
missing-BTF failures: one assembly static call, two reads of native mutable
`jiffies`, six native ops-table address uses whose initializers name a C
callback, and one direct callback-address store. Copying the callback bodies
would not preserve the native addresses used by those instructions. The exact
linked IR has eight aliases, only two of functions, and neither function alias
is called by this image. Thus aliases hide no further direct C callee in this
set. Row-level evidence is in
`results/u-busybox-import-frontier-20261002/`; the guest admissions remain
22/1,071 because this audit made no compiler change or new guest run.
