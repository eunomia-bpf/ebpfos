// SPDX-License-Identifier: GPL-2.0
unsigned int source_fixture_state;

unsigned int source_fixture(unsigned int value)
{
	source_fixture_state = value;
	return source_fixture_state;
}
