# Native extension promises did not bound independent scalar inputs

WK `212020` rejected `inat_get_opcode_attribute` and
`inat_get_last_prefix_id` at unbounded immutable-table reads. Their real LLVM
formals were `i8 zeroext`. LLVM 18 emitted a 32-bit register copy rather than
a byte mask: it relied on caller extension, while stock independent global
verification started with an unconstrained scalar.

Removing the global definition's extension attribute after optimization makes
LLVM emit `r1 &= 255`. Both real functions keep their original instruction
counts (7 and 11), source prototype and table. This differs from inventing an
index bound: the mask implements the source integer width. Static callers and
extern interfaces retain their ABI. The rule lives in
[scalar entry extension](../idioms/scalar-entry-extension.md).

The first generic KVM control independently admitted its byte reader, then
rejected a signed-index table address: LLVM had folded the positive bias into
the load displacement and stock reasoning lost bounds across the negative
shift/add. It executed zero eBPF cases. The revised control tests signed value
extension separately from that unrelated address calculation; both attempts
are retained. Evidence: `results/v-table-fields-20261010.tar.gz` (focused WK
stages, baseline/candidate assembly, host checks and separate KVM logs).
Full-image admission gains remain WK's measurement.
