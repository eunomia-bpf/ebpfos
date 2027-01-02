/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef INTEGER_RECORD_TEST_H
#define INTEGER_RECORD_TEST_H
struct record_byte { unsigned char value; };
struct record_half { unsigned short value; };
struct record_word { unsigned value; };
struct record_full { unsigned long value; };
struct record_bool { _Bool value; };
struct record_nested { struct record_half inner; unsigned short tail; };
struct record_array { unsigned char value[8]; };
struct record_pointer { unsigned long *pointer; };
struct record_ops {
	struct record_full (*full)(unsigned long);
	struct record_pointer (*pointer)(void);
};
#endif
