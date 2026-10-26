# Type-level write authority

The driver uses `effects/type_authority.h` and the existing field binder
before BPF loading. It compares exact-field and type-level authority on the
same scalar program, then checks a correctly typed pointer, forged and
partial pointers, and unrelated function/type authorities. The original
fixture writes `task_struct.flags`; the expanded cases request other fields
of that type. CO-RE supplies their actual kernel offsets. No program is
attached, test-run or published.

Use an existing image with `CONFIG_EBPFOS=y`; a stock kernel or an image
without the component interface cannot consume this load metadata. This
test changes no kernel or verifier rule. For example:

```sh
python3 tools/componentizer/tests/type_authority/run.py \
  --work /var/tmp/type-authority-loads --out results/type-authority-loads \
  --image .build/wk-link-image/image/arch/x86/boot/bzImage
```

The separate source controls in `effects/test_type_authority_source.py`
derive both the original written types and requested fields from actual C
and LLVM, then run the permission tool and differential checker. Wider
permission cannot make a changed source effect fit its original contract.
Neither this bounded control nor metadata expansion is whole-image gain.
