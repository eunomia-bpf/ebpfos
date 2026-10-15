# Composed native object inputs

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Compose trusted pointer fields with bounded embedded structs / WK native-pointee failures | 70 | **1: `truncate_inode_pages_final`** | **4,096 read-only observations per native/eBPF guest match local Linux `stat`** |

[CSV](COMPOSED-NATIVE-INPUTS-20261015.csv). The input search previously handled trusted pointer fields and embedded records separately. It now composes both, retaining source/native layout checks, pointer-only path priority and every loaded-pointer NULL check. `vm_area_struct.vm_file → file.f_inode → inode.i_data` supplies a verifier-typed `address_space`; embedded members use constant, bounds-checked offsets. No cast, annotation, kernel rule or KOperation is added. Host path controls pass, including qualified and out-of-bounds refusals.

One scoped KVM run compares all 70 original roots with retained support bodies: **140 loads, 0→1 full admissions, zero losses**. Original/support IR bodies match across both arms. Three entry objects change. Fresh own-body counts are **41 rejected/29 unchecked → 41 rejected/28 unchecked/1 admitted**. This baseline differs from the preceding 42/28 result: `__cleanup_sighand` now stops earlier at its caller; neither arm admits it.

**Still stopped:** both changed rwsem entries reach CAS retry-loop rejection at instruction44 (baseline28/27); the other 67 objects are unchanged. **69 remain unadmitted; containing WK acceptance and actual source-caller closures are pending.**

Raw: `results/v-composed-native-inputs-20261014/`, including paired receipts, identities, differential logs and checked `checks.tar.gz`. Driver dependencies are frozen from `6d2a2339e` plus this rule; both arms use the same [prior type plugin](LOADER-METADATA-20261014.md), LLVM18.1.3, image `51a53f1c3344` and field table including the preceding landed source-atomic spans. Admission guest: four CPUs/4GiB, unchanged limits. Differential guests: four CPUs/1GiB; native image `20261006-2d3e88d9f` and the same L1 image.

The observer traverses the composed path, reads `address_space.host`, and checks inode number, mode and completion count against each guest's native `stat(/proc/self/exe)`. Filesystem inode numbers differ across boots; each matches its local oracle. **The original truncation and rwsem bodies were not executed.** This checks the input path, not their mutation semantics.
