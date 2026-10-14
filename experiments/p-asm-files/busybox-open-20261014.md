| Group | Size | Newly provided native symbols | Newly admitted eBPF bodies |
|---|---:|---:|---:|
| WK's generated BusyBox boundary | 1,480 | 1,338 (1,383 provided including 45 existing) | Unmeasured; WK pending |
| Unavailable originals | 97 | 0 | 0 |

The one image registers **1,524 distinct IDs** successfully in KVM: 1,383
requested symbols plus 141 existing registrations outside this frontier.
The [CSV](busybox-open-20261014.csv) lists every requested symbol; filter
`status=failed` for 82 missing original BTF FUNC prototypes and 15 names
requiring aliases. No prototype, body, buffer extent or indirect target set
is guessed. Pointer results retain nullable contracts; existing kfunc flags
and argument annotations are preserved. Registration availability does not
establish callability or eBPF admission.

The ordinary registry is allocation-sized; KOperation, filter and per-program
limits remain. Generic host checks select 5,003 additions from 5,009 rows and
exercise the actual registry with 36,864 IDs, overflow/allocation failures,
relocation, sorted flags and unchanged exclusions. The baseline rejects 4,096
IDs with `E2BIG`. One owned, 240-second KVM registration boot returns zero;
no entries are invoked through kfuncs and no per-entry differential is run.
Compiler: LLVM/clang 18; Linux objects retain the current SC verifier and
contracts, with only ordinary registration allocation and count logging changed.

**WK scoped handoff:** `.build/p-busybox-open-20261014/image`,
[generated definition](busybox-open-20261014.def), SHA-256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
Input: [WK boundary](../wk-busybox-open/boundary.csv), SHA-256
`5b1ba47bd03ee5d220bb5cc6036a81b5e355b3fd70d3fad0d9c370075b32a1e1`.
WK owns the 1,012-function scoped check and publishes it before full adoption.
The separate 248-binding effort is paused; SC retains indirect target closure.

Raw: `results/p-native-boundary-capacity-20261014/`, compressed and retained.
It includes initial failed image preparation (archive suffix and obsolete
`KF_TRUSTED_ARGS`), unavailable clang ASan runtimes, corrected host checks,
selection, image build, ID/FUNC_PROTO readback and the registration boot.
The exploratory 4,096-name metadata selection produced no booted image.

[Complete overlapping reasons](boundary-reasons-20261014.md) supersede the
first-failure grouping above: all 97 lack exact BTF prototypes, 61 also lack
code, and 15 also need aliases. Registration definition and image are unchanged.
