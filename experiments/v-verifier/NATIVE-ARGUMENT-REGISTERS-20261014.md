# Native argument register producers

| Group | Size | Newly admitted | Validation |
|---|---:|---:|---|
| Native scalar-only pointee rejection | 70 | **0** | All 70 WK saved verifier logs; no new KVM or differential |

[Per-caller CSV](NATIVE-ARGUMENT-REGISTERS-20261014.csv) records the failing kfunc, argument register, last actual register state and exact saved-log member. WK `200028Z`, compiler `140dbc3c1`, image `51a53f1c3344`: **30 scalar, 20 bounded memory, 14 stack, 3 map values, 3 qualified untrusted memory**. These are first failing calls, not 70 interchangeable struct-type errors. Twelve scalar cases reach cache allocation/free through pointer globals lowered into eight-byte maps; pointer loads return scalar bits. Other scalar cases include field reloads and a user address. Stack records include `xa_state`, `ma_state` and syscall argument constructors.

**Still stopped:** no producer repair yet. The later V replay remains **42 rejected / 28 unchecked**; the atomic differential did not validate a repair of these argument producers. Next change: implement the native pointer-cell producer ABI jointly with P's registration, retaining nullability and lifetime checks, then check the whole 70-root group before any differential. Pointer-bearing stack arguments also need a checked native ABI; an incoming typed-object annotation cannot supply their provenance.

Raw readback: `results/v-native-argument-registers-20261014/` contains the 70 compressed saved logs and counts. Reproduce with `audit_native_argument_registers.py` using WK's run and committed functions table. No compiler or registration rule changed; group acceptance remains pending.

The October15 [source readback](NATIVE-ARGUMENT-PRODUCER-SOURCES-20261015.csv)
confirms why `.ksyms` alone cannot repair the pointer-cell cases: the checker
represents a non-struct native variable as read-only raw memory, including a
variable whose value is a struct pointer. Struct-valued native globals follow
a different, typed path already used by the landed global-object rule. The
remaining cell ABI must preserve the loaded value's source type, nullability
and lifetime jointly with P's registration; changing the caller's BTF spelling
does not supply it. The two walk regressions additionally need their actual
caller-frame/interior-pointer lifetime: `__set_nameidata` publishes that stack
frame through `current->nameidata`. No new rule, KVM run, differential or
admission gain is claimed by this readback. The previously pushed70-root
comparison remains1→2 admitted; the latest WK result still has both walk losses.
