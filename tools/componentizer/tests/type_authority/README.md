# Type-level write authority

The driver uses `effects/type_authority.h` and the existing field binder
before BPF loading. It checks the default type-level authority using the
original field certificate, then checks correctly typed, forged and
partial pointers. Optional projection hints cannot remove the original
certificate's type grant; real callee-owner separation is covered by
`runtime/tests/test_type_authority_kvm.py`. The original
fixture writes `task_struct.flags`; the expanded cases request other fields
of that type. CO-RE supplies their actual kernel offsets. No program is
attached, test-run or published.

Use an existing image with `CONFIG_EBPFOS=y`; a stock kernel or an image
without the component interface cannot consume this load metadata. This
test changes no kernel or verifier rule. For example:

```sh
make kvm-test KERNEL_IMAGE=/workspaces/prepared/bzImage GUEST_CONFIG=/workspaces/prepared/type_authority.json
```

The shared guest configuration supplies this case's prepared inputs:

```json
{
  "tools/componentizer/tests/type_authority": ["--work", "/var/tmp/type-authority-loads", "--image", "/workspaces/prepared/bzImage"]
}
```

The separate source controls in `effects/test_type_authority_source.py`
derive both the original written types and requested fields from actual C
and LLVM, then run the permission tool and differential checker. Wider
permission cannot make a changed source effect fit its original contract.
Neither this bounded control nor metadata expansion is whole-image gain.
