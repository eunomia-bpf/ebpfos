// SPDX-License-Identifier: GPL-2.0
extern void writel(unsigned int value);

unsigned int source_fixture(unsigned int value)
{
	writel(value);
	return value;
}
