# A migration schema used a different character encoding

Identical record sizes and offsets do not make planning BTF and emitted BTF
the same type. Clang's default signed `char` and Linux's `-funsigned-char`
produce different member encodings and therefore different type versions.

The [exec-container migration analysis](../archive/experiments/rt-component-runtime/binprm-layout-analysis.md)
retains the completed separate native/eBPF KVM pair in
`results/rt-binprm-layout-20261014-04/`. Both execute 160 original calls,
eight closed switches and all rollback/refusal controls with zero failures.
The report then refuses because the planned 408/416-byte container versions
differ from the actual component versions. The inner `linux_binprm` contains
`char buf[256]`; the schema omitted the product compilation's unsigned-char
setting. The version descriptions already included the encoding correctly.
This is producer drift, not a missing hash fact or an observed wrong result.

The final schema recipe uses the same unsigned-char/short-wchar ABI choices.
The C++ contract packager's `--storage-schema TYPE=FILE` compares each supplied
migration schema with the actual exported storage type before emitting a
contract. It protects the observed planned/published mismatch; it is not an
input-provenance check or a verifier change. Both original signed-char
schemas now refuse without creating output. Default basic contracts remain
byte-identical. A fresh native/eBPF pair tests the corrected publication;
complete histories and all five admitted executables equal the preceding
pair, while planned and actual BTF versions now agree.

[Design type versions](../../docs/design.md) owns compatible storage and joint
publication. BTF equality still supplies neither semantic member identity
nor complete object/user discovery. Read actual emitted BTF alongside planning
BTF, including nested arrays and integer encoding; bytewise behavior tests
alone may miss the contract mismatch. The separate
[pointer-width lesson](raw-btf-pointer-width-inference.md) covers missing ABI
width, and [layout versus callable prototype](shared-state-layout-versus-call-prototype.md)
keeps storage compatibility distinct from entry signatures.
