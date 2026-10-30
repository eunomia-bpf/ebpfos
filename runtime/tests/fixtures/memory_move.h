/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef MEMORY_MOVE_FIXTURE_H
#define MEMORY_MOVE_FIXTURE_H
struct memory_move_input {
	unsigned long source, destination, length, kind;
	unsigned char bytes[4160];
};
unsigned long memory_move_case(void *context);
__attribute__((__noinline__, __used__)) unsigned long memory_move_case(void *context)
{
	struct memory_move_input *input = context;
	unsigned char *source = input->bytes + input->source;
	unsigned char *destination = input->bytes + input->destination;
	if (input->kind == 0)
		__builtin_memmove(destination, source, 1025);
	else if (input->kind == 1)
		__builtin_memmove(destination, source, 4096);
	else
		__builtin_memmove(destination, source, input->length);
	return destination[0];
}
#endif
