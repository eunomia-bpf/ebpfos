/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_NATIVE_RECORD_H
#define P_NATIVE_RECORD_H
#include "record_result.h"
struct byte_prefix { word tag; const char *bytes; word extra; };
#define NATIVE_RECORD_BIAS 0x5678ace012345681UL
struct native_record_ops {
 struct byte_first (*first)(word);
 struct byte_second (*second)(word);
 struct byte_only (*only)(word);
 struct byte_both (*both)(word);
 struct byte_wide (*wide)(word);
 struct byte_array (*array)(word);
 struct byte_prefix (*prefix)(word);
};
static inline word native_record_expected(unsigned kind,word x)
{ return x&8 ? ~(word)0 : record_result_expected(kind==6?4:kind,x); }
#endif
