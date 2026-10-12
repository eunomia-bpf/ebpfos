# User-access windows across CFG, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| One dominating STAC token through loops and all CLAC cleanup arms; refuse nested windows, escaping paths and ordinary C calls | WK pending; nine originals newly compile, 20/24 clear STAC | Existing window family extended: 1,024 separate-native/L1 pairs, zero AC/scalar/data differences or guard failures; 165 verifier instructions, 492 JIT bytes |

Newly compiled: `futex_lock_pi_atomic`, `handle_exit_race`, `fault_in_readable`,
`__x64_sys_pselect6`, `copy_compat_iovec_from_user`, `copy_iovec_from_user`,
`check_zeroed_user`, `strncpy_from_user`, `strnlen_user`. All 24 affected WK
inputs match; paired recipes differ only in the assembly header. Twenty-two
host controls pass. Remaining store/atomic recovery, stack/return and
ordinary-call barriers stay explicit. No new pointer or user-address authority.

Native Linux #14 runs separately from fixture-free L1 #28. The family carries
an open window through 1–8 loop iterations and both cleanup arms; arithmetic
flags are caller-clobbered, and no user memory is accessed. The old lowering
still refuses that source CFG. One initial standalone-lifter/plugin mismatch
failed before any guest; raw retains it. Guests are bounded/owned and cleaned
up. No separate whole-image run or canonical asset copy; the private native
build was reused in place.

Raw: `results/p-user-window-cfg-20261012/`, compressed after publication as
`results/p-user-window-cfg-20261012.tar.gz`; [key CSV](user-window-cfg-20261012.csv)
retains exact images, counts, verdicts and remaining diagnostics.
