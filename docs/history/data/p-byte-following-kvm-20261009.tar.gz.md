# LOCK byte masks with a following aligned scalar read

Raw: `results/p-byte-following-kvm-20261009.tar.gz`.
[CSV extract](p-byte-following-kvm-20261009.tar.gz.001.csv) preserves the saved
commands, KVM result fields, verifier diagnostics and artifact classifications.
This maintenance step ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Reuse a complete aligned integer-word read guaranteed after a LOCK byte-mask operation | No newly admitted kernel function established; whole-image rule attribution unmeasured | 1,024 separate native/eBPF pairs, zero differences; execution and canonical stock loads recorded successful. |

The `narrow-bits` driver covers OR8mi/OR8mr, AND8mi/AND8mr and
XOR8mi/XOR8mr: every byte offset in initialized integer fields,
immediate/register masks, full-word effects and neighboring fields.
The recorded mode uses following alignment, not late memory.
Its summary describes atomic linearization through word-mask equivalence;
these sequential pairs are not a concurrency stress proof or universal
source-equivalence proof.

Saved commands build the `NARROW_FOLLOWING_DRIVER` with clang-18, lower through
`p-x86-lower,default<O2>,verify` using the historical candidate plugin, and
emit BPF v3 with llc-18. A separate `NATIVE_ORACLE` executable supplies outputs.
The recorded native and admission KVM commands use
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`; BPF execution uses
`.build/u-endstate-kernel/arch/x86/boot/bzImage`. Admission names the canonical
BTF. These paths describe the saved inputs, not a newly verified image hash
or today's compiler identity.

Both saved verifier logs report 3,151 processed instructions against the
unchanged 1,000,000 limit, six states per instruction, 210 total states and
187 peak states. Successful loading is separate from the paired execution
result and supplies no BusyBox boot or whole-kernel admission claim.

Prior reader-v9 inspection streamed selected text in full. Repeated identical
log lines retain counts and source coordinates, not their repetition order.
Artifact/ELF classifications are build diagnostics; object instructions,
canonical IR/BTF/images and source bytes were not copied. The CSV preserves
the recoverable observations and original command boundaries. Earlier
bounded-reader history remains in Git.
