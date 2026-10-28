/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef P_NATIVE_STACK_TYPES_H
#define P_NATIVE_STACK_TYPES_H
#include "types.h"
struct abi_wide { word a, b, c; };
/* Result lies in the component context output region. */
struct fixture_context { word input; word reserved[21]; word result; };
struct stack_request { unsigned int fd, tier; word input, result, result2, result3; };
word compiled7(word,word,word,word,word,word,word);
word compiled10(word,word,word,word,word,word,word,word,word,word);
word compiled_byval(struct abi_wide,word);
word compiled_rollback(word,word,word,word,word,struct abi_pair,word);
struct abi_wide compiled_sret(word);
#define STACK_REQUEST_BASE 0x50530000U
#endif
