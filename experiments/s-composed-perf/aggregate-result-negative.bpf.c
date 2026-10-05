// SPDX-License-Identifier: GPL-2.0-only
/* Negative native ABI probes; not product entry generation. */
__attribute__((section(S_BAD_RETURN_SECTION), used))
int rejected_native_result(void *context) { return 0; }
__attribute__((section("license"), used)) char result_license[] = "GPL";
