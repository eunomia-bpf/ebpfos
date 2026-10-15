# Native contracts before read lowering — withheld

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Infer existing native object requirements before read/callback lowering / scalar accesses | 65 | **0; 3→3** | Not run |
| Same rule / walk regressions | 2 | **0; 0→0** | Not run |

[CSV](NATIVE-CONTRACTS-BEFORE-READS-20261015.csv). One paired KVM scope,134 loads; zero losses, five changed objects. All67 baseline ELFs match the preceding read-slice scope; the new input pass preserves all67 instruction bodies. Real support remains. Added pass72cdb5acc plus saved patch; other frozen plugins/driver4bdeb2c4fd from the preceding scope, LLVM18.1.3, unchanged L1 image351475e5dc93, four CPUs/4GiB and unchanged limits. No original body executes; WK acceptance remains pending for prior landed rules.

**Candidate withheld.** `task_dump_owner` receives a real current-task BTF input, then rejects `real_cred` as `untrusted_ptr_or_null_` at33. `exit_creds` really stores NULL, so this needs U’s construction/live/deletion and lifetime proof, rather than a universal nonnull tag. Both walks and `tty_update_time` still lack typed caller producers; `__anon_vma_prepare` retains its scalar read. Next change targets those producer/phase obligations with U/P before rescheduling this pass.

Raw: `results/v-native-contracts-before-reads-20261015/`, including saved candidate patch, full group receipts and checked compressed build archive. Initial host-only screens and failed diagnostic builds remain; none supplies admission credit. The kernel static libbpf archive failed shared-plugin linkage; the existing shared-soname recipe repaired it. Canonical inputs/images stayed borrowed.
