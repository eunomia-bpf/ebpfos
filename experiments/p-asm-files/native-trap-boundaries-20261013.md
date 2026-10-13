# Original TRAP boundaries

Raw: `results/p-native-trap-20261013/` (compressed, retained).
[Key CSV](native-trap-boundaries-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Capture original BUG/WARN declarations; distinguish code-address dependencies from calls | 0 claimed; scoped `BUG_func` import reports zero calls | Existing [UD2 family](terminal-trap-20261012.md): 16 pairs, eight actual #UD pairs; unchanged, not rerun |

SC/WK handoff: `BUG_func` is the existing six-byte `void(void)` boundary.
In WK's prepared `prep_patch_site`, its address participates in alternative
patching (`select`, `ptrtoint`, subtraction); importing its body leaves these
uses present. Registration alone cannot satisfy that address obligation.

The shared capture now retains the original `__WARN_trap` declaration:
`void(struct bug_entry *, ...)`. Its six-byte native entry has no image FUNC
BTF and a caller-frame/varargs protocol. `exc_invalid_op` has a 168-byte
`pt_regs` parameter, but requires architectural IRQ entry/exit; that static
size grants no call authority. Keep original source-site WARN records and
continuation when selecting a callable boundary.

Two configured declaration readbacks pass. The initial encoder omitted their
static BTF variables; the existing global-variable encoder recovers both.
The four selected names have no rows in the retained BusyBox execution list.
No registration, new KOperation, guest or full-image batch was added. WK
keeps the sole batch and queued image; these candidates remain SC/WK work.
