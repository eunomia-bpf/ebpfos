# Remaining type regression

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Express a complete immutable record's actual zero sentinel as a scalar row bound; outline its nested read-only exit predicate into an ordinary global function; fold flag predicates through the actual allocation and scalar word masks | Focused `acpi_pnp_match` independent body restored. **WK full-run delta pending** | 4,096 separate native/eBPF KVM pairs, zero differences across six output words; 24 distinct returns; constructor, matcher and outlined predicate independently admitted; 60,242 processed instructions |

The bound comes from the first concrete zero byte in the initializer, not an
iteration cap. Original reads, exits and updates remain. Outlining excludes
stores and regions needing output slots; it uses the existing read-address
ABI and adds no pointer-provenance or write contract. Native compilation and
all stock verifier limits remain unchanged.

Final focused Linux logs mark `acpi_pnp_match` safe for any matching prototype
arguments. The complete load still rejects in the later `strlen` check at
1,000,001 processed instructions. This is independent-body recovery, not
closure admission or Linux closure execution. The same rule fires on WK's
prepared unit 16325. No V whole-image batch was run; WK alone measures gains.
Host checks cover 969 record/effect comparisons and 1,802 storage/predicate
comparisons, including exclusions, native preservation and idempotence.

LLVM 18.1.3; BPF KVM uses unchanged stock-verifier image #108
(`48cdc9785170`, SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`).
The native guest separately boots
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`; canonical IR/BTF/images
are referenced in place. [Key data](ACPI-REGRESSION-20261010.csv) records final
verdicts and failed candidates. Raw `results/v-acpi-regression-20261010/`
contains commands, bitcode, objects and KVM logs, retained compressed as
[v-acpi-regression-20261010.tar.gz](../../results/v-acpi-regression-20261010.tar.gz).
