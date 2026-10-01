# KOperation round 20: state-root provenance

The saved normal x86 Kbuild command rebuilt `kernel/time/hrtimer.c` as LLVM
IR with Clang 18.1.3. The existing closure, strict KOperation, U binding,
M2 arena ABI and line-location passes emitted BPF ELF for `hrtimer_active`:
four asm forms were lowered, none remained unmapped. This is the first
matching-image source-entry probe here that actually reads object state.

The exact pinned image from rounds 16–19 (SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`)
has an 80-byte `hrtimer`, with `base` at byte 48 and `is_queued` at byte
56. The rebuilt IR debug type and emitted first load use those same offsets.
The relevant source/header paths did not change from the image's source
commit to this build. The image was built from a shared dirty checkout.

In a real four-vCPU KVM guest, libbpf submitted the generated
`f_probe_entry` to the stock verifier. The verifier rejected it at
the first load, `*(u64 *)(r1 + 48)`, with `R1 invalid mem access
'mem_or_null'`. The synthetic entry passes null; the arena ABI presents
it as a nullable root with no nonnull proof. The rejection is correct.
This probe was **not executed** and says nothing about admitting a genuine
typed timer route. The next generic requirement is an entry-root contract
that supplies a verifier-recognized live object or initialized arena state;
rewriting the load or weakening pointer checks would not establish it.
Raw source command, IR, object and guest verifier log are under
`results/p-kop-20261001/matching-image-20/`.

The previously saved round-17 cross-image KVM log contains 13 first
invalid-memory-access stops. [access-frontier.tsv](access-frontier.tsv)
classifies their observed first bad address: nine are derived from a null
synthetic argument, three from pointer values loaded out of global data
maps and treated as scalars, and one from an absolute machine address.
This is a failure taxonomy, not evidence that any of those 13 would pass
with a different entry. The matching-image timer reproduces the first
category. Arena compat provides isolation, not verification.

The fixed 139-candidate whole-tree loop was not rerun and remains at its
round-16 baseline: **35 codegen, 0 verifier, 0 takeover**. No lowering
rule was added. Next independent work: resolve the `func_info` metadata
stop, then revisit a typed state-root route and the call ABI frontier.
