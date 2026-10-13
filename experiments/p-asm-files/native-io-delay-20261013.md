# Original I/O-delay boundary

Raw: `results/p-native-io-delay-20261013/` (gzip throughout).
[Key CSV](native-io-delay-20261013.csv); [family comparisons](native-io-delay-20261013-pairs.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Register original `native_io_delay(void)` with `KF_DESTRUCTIVE` | WK pending; no eBPF-body credit for the native leaf | 16,384 compiled / 4,096 separate native cases, four strategies; zero mismatches; three permission controls pass |

Linux retains its boot/DMI-selected `0x80`, `0xed`, `udelay` and `none` paths,
including both original port writes and the calibrated delay call. Its 47-byte
native body has the original zero-argument BTF prototype. No incoming AL value
is invented as a C argument, no instruction is lifted and no KOperation is added.

All 14 direct original callers carry 133 ABI-checked native imports; twelve compile
and two serial functions retain their indirect-call stops. All fifteen selected
originals had zero own-body admissions in completed WK `212637`; no regression
or new original admission is claimed. WK's saved overlapping blocking count is
13,268 compiled functions, including auxiliaries, not a predicted admission gain.
V retains ownership of the leaf's eBPF form; SC/WK can consume the new registration.

One existing IRQ-family driver adds the delay call inside balanced local/nested
regions. Four separate native/eBPF boot pairs select the four strategies; every
IRQ-state/guard/data comparison matches. Actual port/bus effects and exact delay
duration are unmeasured. Authorized component loading succeeds; missing
CAP_SYS_BOOT and ordinary programs reject. Eight four-CPU/1-GiB guests have
independent 240-second deadlines, request power-off and are reclaimed.

The 31-import image is an incremental link of retained original objects in place,
with a diagnostic boot oracle; it is not WK's frozen 32-import image or a full
batch. A first host declaration-text assertion omitted retained metadata and
failed before any guest; its controller/output are retained separately.
