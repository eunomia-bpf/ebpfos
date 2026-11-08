# Complete-record copy regression

This is one WK regression, `copy_irq_alloc_info` (current ID 2110), extracted
from the canonical IR. The original body copies or clears 72 bytes. It is not
rewritten or substituted. Address lowering must leave its existing complete
representation-copy interface intact, before and after preparation.

The raw archive `results/u-copy-regression-20261010.tar.gz` contains the small
original source unit, frozen/corrected units, compiler identities and exact
build/replay commands. Prepare the original unit with each `units` binary,
extract its single function, run the frozen `001808Z` lowering stages (use the
corrected `arg-packets.so` for the corrected variant), then the frozen WK driver
and BPF codegen. `null-entry.cpp` clones only the diagnostic caller and supplies
NULL to the second argument; the Linux body stays unchanged. Compile
`native.c` with the **original** unit's x86 object and `control.cpp` with libbpf.

With those scoped outputs in one build directory:

```sh
python3 tests/record-copy-regression/run.py \
  --build .build/u-copy-regression \
  --out results/u-copy-regression-20261010/kvm-final \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage
```

The canonical guest checks stock admission; execution uses the same canonical
configuration plus the existing L1 syscall-test-run relocation for CONFIG_NET=n.
Native Linux runs separately. Both source branches get 256 inputs, all 72 output
bytes are compared, and the source stays unchanged. Native destination guards
are also checked. These are valid private object representations, with no
pointer dereference, shared-object takeover or memory-model claim. The full WK
admission check is now complete: WK `035509Z` restores the named body and its
closure, with [both-round rows](../../archive/experiments/u-imports/wk-035509-effects-20261010.md)
and [differential key data](../../archive/experiments/u-imports/control-results-20261010.csv).
Failed setup attempts and any libbpf BTF fallback are retained; a fallback
cannot count as success.

The measured compiled guest's poweroff printk interrupted a base64 line.
Removing that one observed line recovered an archive with valid gzip CRC and
all verifier logs; the original serial stream and exact recovery are retained.
The reproducer suppresses kernel printk during this transport (`loglevel=0`).
