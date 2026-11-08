# Queue the thirteen-import CR4 guest

Raw: `results/wk-native-cr4-handoff-20261012/`. [CSV extract](wk-native-cr4-handoff-20261012.csv).

SC's pushed [original CR4 boundaries/CSV](../../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md),
parent `7bbb14ecd`, pins kernel `4de928bd5`. WK verified the published image,
descriptor ELF, original inline LLVM template, configuration, native list and
matching libbpf hashes against the actual artifacts. The configuration delta
from the canonical guest is empty. The thirteen-entry list is frozen from that
committed kernel pin; no canonical IR, BTF or image is copied.

The queued guest is `/var/tmp/sc-native-inline-cr4-20261012/image`, image
`191122ef5d684c123d55d9e6650117c95764f3ce496f010b1aa6d2588538c3b2`,
descriptor ELF `39c1de67d65c10bf456bf5238732da7f94e58cbcba0ac37693d43e11463960fe`.
The matching library remains `7adc6c16ff9f`, and the original inline template is
`4811cf2c1214`. These are distinct from the guest's extracted `.BTF` byte hash.
The refresh request records expected image/ELF hashes and the exact frozen list
and library. The existing runner freezes the small inline template when the
new wave starts and includes it in actual preparation/cache recipes.

The active eleven-import wave `wk-20261012T212637Z`, image `fb4facfe88af`,
continues unchanged. Only after its completed audit does the sole controller
adopt this queued guest, retaining four CPUs/4096 MiB, four compiler workers,
six load-preparation workers, batch size 128 and unchanged verifier limits.
This handoff starts no compiler or KVM run and claims no admission, closure or
BusyBox gain.

SC's separate four-CPU/1-GB load checks admit two original TLB callers while
three other source checks retain map-ownership or ordinary-callee barriers.
They execute no hardware calls. Those scoped results do not establish the
whole-image effect; WK's one headline set remains the completed baseline until
the queued wave is measured. The declared set remains 169 functions; two
already-declared CR4 boundaries become registered imports in this image.

Compressed handoff metadata may retire only after this analysis and CSV are
pushed. The queued request, frozen list and consumed image/library/template
remain in place.
