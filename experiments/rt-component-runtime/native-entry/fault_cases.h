/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FAULT_CASES_H
#define RT_FAULT_CASES_H
#define RT_FAULT_CASES 12
static const unsigned long long fault_addresses[RT_FAULT_CASES]={
 0,1,4096,0x7fffffffefffULL,0x7ffffffff000ULL,0x7fffffffffffULL,
 0xffff800000000000ULL,0xffffffffff5ff000ULL,0xffffffffff600000ULL,
 0xffffffffff600fffULL,0xffffffffff601000ULL,0xffffffffffffffffULL
};
struct fault_results {unsigned long long zero[RT_FAULT_CASES],nonzero[RT_FAULT_CASES],words[RT_FAULT_CASES];};
#endif
