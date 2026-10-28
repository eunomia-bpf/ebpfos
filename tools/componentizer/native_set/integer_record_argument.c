// SPDX-License-Identifier: GPL-2.0-only
// Record arguments are outside the single-register result change.
#include "integer_record_test.h"
extern struct record_bool record_bool(unsigned long);
extern unsigned long record_consume(struct record_bool);
unsigned long argument_control(unsigned long input)
{
	return record_consume(record_bool(input));
}
