# WK: size hidden output storage before ABI lowering

Raw: `results/wk-20261010T162136Z/early-compiled-gains-162136-4/driver-sizing-control/`. [Before/after stock verdicts, body hashes, storage extents, named checks and host controls CSV](wk-20261010T162136Z-driver-sret-storage.csv). This repair changes the measurement entry's private output allocation; Linux bodies, callee bodies and stock verifier rules/budgets remain unchanged. Entries are loaded, never executed.

The [all-32 early selection/CSV](wk-20261010T162136Z-early-gains-4.md) compiles `rtc_ktime_to_tm` but its stock load stops at measurement-entry instruction 5: `invalid access to map value, value_size=16 off=0 size=36`. Neither named Linux body begins its independent check. Closed multi-body preparation adds the driver before ABI lowering. RTC's native physical signature has a leading `sret(%struct.rtc_time)` pointer, but the logical C debug/BTF signature omits that parameter. The existing count-matched lookup therefore cannot size this hidden output, and the fallback creates one byte of output storage within a 16-byte map containing the scalar input too.

`batch_driver.cpp` now uses the explicit SRet attribute type and module data layout to allocate its fixed, sized output extent before trying logical BTF/debug lookup. The maxima preserve a known physical extent when another description is smaller. Unknown/scalable descriptions retain the existing diagnostic path; zero-initialized test storage introduces no callee pointer tag or kernel-object authority.

| Measured property | Frozen driver | Repaired driver |
|---|---:|---:|
| Hidden output storage bytes | 1 | 36 |
| Load instructions | 144 | 144 |
| Named RTC own-body verdict | not checked | admitted |
| Named `rtc_time64_to_tm` verdict in this load | not checked | admitted |
| Load return code | -22 | 0 |

An unmodified source rebuild first matches the frozen driver byte-for-byte. Regenerating the old closed-group object with the frozen compiler passes matches the exact parent object, SHA256 `ff99306b42a5b397548ab6295fb9f6ba6e40aec040becaa499db47bd6db266a6`. The repaired object is `f5e4d3668903446f65fcae1c03a8d8e3c2b9a62601ffeab2bb04437e00fdfa75`. The 1,096 bytes of `.text` containing both Linux subprograms are identical; the driver IR differs only in hidden output storage size. The map/measurement entry and associated object metadata change normally. This establishes a measurement construction fix, with no source-body rewrite or semantic-equivalence/execution claim.

One four-vCPU canonical stock KVM guest loads the repaired object, retaining its real compiled `rtc_time64_to_tm` body and both BTF prototypes. Both named globals receive actual success markers; the load succeeds. The guest/load-attribution phase takes 8.272626s, excluding builds, preparation, host controls and publication. Independent readback reparses the triplet, reproduces both named successes and joins the actual source graph; the existing fixed point confirms the two selected bodies closed. That selected closure evidence is distinct from the full image: the active parent keeps its original driver/object/verdict, and its rows are untouched. The watcher adopts this source repair in its next normal incremental run. The new exact-object raw verdict is saved in the existing offline content-addressed cache for reuse if that same object recurs.

The host regression synthesizes a native nine-integer result with a real helper and a normal pointer-output control. The old driver allocates one byte for SRet, the fixed driver allocates 36, and normalized IR preserves the source bodies/ABI. The normal pointer-output case remains byte-for-byte unchanged. The committed test works with the current driver alone and accepts an optional pre-fix driver for the stronger comparison; both modes pass. Each generated module passes LLVM verification. These host controls establish no KVM execution beyond the separate real load above.

The first fixed-driver build fails before any guest: libbpf returns `__s64` (`long long`) while `int64_t` is `long` on this host, so `std::max` cannot deduce one template type. The explicit conversion to `int64_t` preserves the signed resolver value and repairs the build. `first-fixed-build.gz` and its source remain beside the successful build; the [existing SRet lesson](../../lessons/native-sret-is-still-an-aggregate-result.md) records both sizing and host-type facts. All raw control outputs stay compressed. Generated control units/objects are deleted only after this analysis and CSV are pushed; active parent inputs remain untouched.

U's typed-store extension remains withdrawn, so no L1 gain is claimed. The complete rerun's few-minute target remains unmet. Full admission/closure totals, all-eBPF boot and BusyBox are not established by this two-body measurement repair.

After commit `33295a327` and its analysis/CSV are confirmed on `origin/main`, the two-body `per-function.jsonl.gz` is published under the control raw directory. The control releases 23 generated work files (62,864,378 bytes), its duplicate load objects and intermediate driver units. Compressed source recipes, build failures/successes, stock triplets, named rows and readback/cleanup JSON remain. `control-cleanup.json.gz` records the paths and byte counts; zero active parent inputs are removed.
