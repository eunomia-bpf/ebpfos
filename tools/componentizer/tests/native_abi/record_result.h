/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_RECORD_RESULT_H
#define P_RECORD_RESULT_H
#include "stack_types.h"
struct byte_first { const char *bytes; word tag; };
struct byte_second { word tag; const char *bytes; };
struct byte_only { const char *bytes; };
struct byte_both { const char *first, *second; };
struct byte_wide { const char *bytes; word tag, extra; };
struct byte_array { const char *bytes[3]; word tag; };
struct record_result_request { unsigned kind, reserved; word input, result; };
#define RECORD_RESULT_REQUEST 0x50524553U
static inline word record_result_expected(unsigned kind,word x)
{
 const char lower[]="0123456789abcdef",upper[]="0123456789ABCDEF";
 if(kind==0)return (word)(x&1?lower[2]:upper[3])*3+(x*7)*5;
 if(kind==1)return x*11*3+(word)lower[16]*5;
 if(kind==2)return lower[4];
 if(kind==3)return (word)lower[1]*3+(word)upper[2]*5;
 if(kind==4)return (word)lower[0]*5+x*13*3+(x+1)*17*7;
 return (word)lower[1]*3+(word)lower[2]*5+(word)lower[3]*7+x*11;
}
#endif
