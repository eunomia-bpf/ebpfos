# BTF bounds for generated native kfunc imports (2026-10-04)

The generated cut registration previously accepted a `const` pointer to a
scalar BTF type without a length. The stock verifier can bound one pointed-to
scalar, while native functions such as `strcmp`, `strlen`, and the bitmap
scans may read beyond it. `cut_register.c` now requires an explicit BTF
`__sz`/`__szk` pair or `__str` parameter suffix for scalar or void buffers.
It also recognizes an RCU-tagged const struct argument and emits `KF_RCU`;
RCU-tagged nullable struct returns retain `KF_RET_NULL |
KF_RCU_PROTECTED`. Mutable pointers and returns with no lifetime contract
remain deferred. The source BTF supplies these annotations; the generator
does not invent size or ownership facts.

Against the pinned 1,352-symbol import manifest and matching BTF, the
existing 18-ID capacity is unchanged. Six unsized pointer imports leave the
bounded set: `_find_next_zero_bit`, `_find_next_bit`, `_find_last_bit`,
`strcmp`, `strnlen`, and `strlen`. Six previously deferred scalar imports
fill those places. This image's selected 18 have no pointer flags; the new
size and RCU annotation branches are available when BTF supplies them.
The generator reports 21 `pointer_needs_size_or_type` imports, up from three.
Neither verifier nor registration limits changed.
The committed kernel include is generated for a different BTF build and is
unchanged; the paired images carry their exact-image generated includes.

I built paired images from pinned kernel source `f696333e3`, the committed
one-set wiring at `27c3c9a34`, and the canonical LTO config in one reused
build directory. The generated include is the only source difference between
arms. Both images preserve the canonical KOperation IDs; the fixed loader
archive is SHA-256
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
Control image SHA-256 is
`2fb3d5c6498e7507d9b1fbb23b1d294f4f06ea41413e99f4676eae94ae877e5c`;
candidate is
`efe4690d603f1b272ff2fa2b3499c825f86e9bc0a44ac491d967de91182631bf`.

| Pinned 1,031-function cut, nine four-vCPU KVM batches per arm | BPF compiled | Stock admitted | Native permission | Exclusive map | KOperation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous generated list | 872 | 223 | 87 | 0 | 0 |
| Bounded-pointer generated list | **872** | **223** | **87** | **0** | **0** |

All 18 guest batches exited 0 with complete case markers. The only two
changed first diagnostic strings were console interleavings; their failure
classes did not change. The admitted objects retain 1,077 static native
call sites. There is **0 compiled / 0 admitted / 0 composed** movement in
this step; the latest separate composed route remains 23 substituted / 20
exercised, and runtime `D_L` was not rerun. The non-LTO diagnostic builds
under the same raw directory are excluded because their BTF IDs differ from
the pinned objects. Raw generation reports, build logs, decision tables and
KVM logs: `results/u-register-audit-20261004/`.

The 87 remaining denied native calls require effect or lifetime facts absent
from the matching BTF, or source-body compilation that reaches another
barrier. Registering context-sensitive void functions only from a prototype
would not give the verifier those facts. Synthetic-entry admission is not
live execution; arena compatibility provides isolation, not verification.
