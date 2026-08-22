// SPDX-License-Identifier: GPL-2.0
extern unsigned int missing_provider(unsigned int value);

unsigned int source_fixture(unsigned int value)
{
	return missing_provider(value);
}
