// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
struct opaque;
struct value { word bits; };

static __attribute__((noinline)) word original(struct opaque *unused,
					      struct value *data, word state)
{
	(void)unused;
	word value = data->bits + state;
	data->bits = value;
	return value ^ state;
}

static __attribute__((noinline)) word packet_original(struct value *data, word state)
{
	word old = data->bits;
	data->bits = old + 1;
	return old + state + (unsigned char)state;
}

void oracle(unsigned kind, word state, word *out)
{
	struct value data = { state ^ 0x9e3779b97f4a7c15UL };
	out[0] = kind == 1 ? packet_original(&data, state) :
		original((struct opaque *)0, &data, state);
	out[1] = data.bits;
	out[2] = data.bits ^ out[0];
}
