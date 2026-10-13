# Original idle hardware boundary

Raw: `results/p-native-idle-20261013/` (compressed, retained).
[Pairs CSV](native-idle-20261013.csv), [summary CSV](native-idle-20261013-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register original `default_idle` as a destructive native kfunc | WK pending; one native dependency supplied | Balanced idle/IRQ family: 4,096 compiled cases match 1,024 native cases; zero IF/data differences |

The unchanged 24-byte Linux body keeps buffer clearing, adjacent STI/HLT,
and IRQ disable after waking together. Its actual `void(void)` prototype is
checked. The canonical body imports as a declaration; it is not an eBPF
admission. A direct contract control admits; missing `CAP_SYS_BOOT` and an
ordinary import reject. Idle caller context remains a source execution
obligation. SC's smaller inline-frame recovery is still pending.

Two independent four-CPU, 1-GiB KVM boots run the same family from original
Linux declarations: a built-in native oracle, then compiled eBPF logic calling
the registered originals. Only the oracle boot enables its diagnostic initcall.
All regions restore entry IF and preserve the data word. Other flag bits and
microarchitectural buffer clearing are not differential claims. Both owned
240-second guests complete, request power-off, and are reclaimed.

Incremental 27-import image `.build/p-native-idle-20261013/image`
(`a024f114db22`) reuses existing Linux objects and the unchanged verifier;
the added registration is kernel `9e549e177`. Its frozen list excludes SC's
five later IPI imports. The shared relinker accepts a diagnostic
object and regenerates Linux's initcall order. WK's active/queued images remain
fixed. Saved WK source reach is 13,165 compiled ancestors, overlapping and
not an admission projection; the historical BusyBox blocker reaches 841 paths.

ELF readback also corrects the earlier IRQ report/CSV: its registration set
has 26 entries (216 bytes), including five APIC bindings. The IRQ results and
image hash are unchanged.
