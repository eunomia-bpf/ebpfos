// SPDX-License-Identifier: MIT
#include <stddef.h>

int main(void)
{
	unsigned int cases = 0;
	for (unsigned int source = 0; source < 16; source++)
		for (unsigned int dest = 0; dest < 16; dest++)
			for (unsigned int length = 0; length <= 16; length++) {
				unsigned char actual[32], expected[32], saved[16];
				for (unsigned int i = 0; i < 32; i++)
					actual[i] = expected[i] = (unsigned char)(i * 7 + cases);
				for (unsigned int i = 0; i < length; i++)
					saved[i] = expected[source + i];
				for (unsigned int i = 0; i < length; i++)
					expected[dest + i] = saved[i];
				__builtin_memmove(actual + dest, actual + source, length);
				for (unsigned int i = 0; i < 32; i++)
					if (actual[i] != expected[i])
						return 1;
				cases++;
			}
	return cases == 16 * 16 * 17 ? 0 : 2;
}
