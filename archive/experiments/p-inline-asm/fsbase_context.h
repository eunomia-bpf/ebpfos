/* SPDX-License-Identifier: GPL-2.0-only */
/* Test inputs: canonical user addresses, including nonzero upper halves. */
#ifndef P_FSBASE_CONTEXT_H
#define P_FSBASE_CONTEXT_H
static unsigned long fsbase_input(unsigned seed)
{
	if (seed == 0) return 0;
	if (seed == 1) return 1;
	return 0x123400000000UL | ((seed * 0x9e3779b9UL) & 0xffffffffUL);
}
#endif
