// SPDX-License-Identifier: GPL-2.0-only
// Compiled separately from callers so their error-result uses remain present.
__attribute__((noinline)) unsigned long counter_before(
    unsigned index __attribute__((btf_decl_tag("arg:max:9"))), unsigned long amount) {
 return index+amount;
}
__attribute__((noinline)) unsigned long counter_after(unsigned index,unsigned long amount) {
 return index+amount;
}
__attribute__((noinline)) unsigned long counter_guard(unsigned index,unsigned long amount) {
 return index+amount;
}
