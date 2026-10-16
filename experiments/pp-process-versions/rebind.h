/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#define PP_REBIND_LENGTH (64UL*4096)
#define PP_REBIND_PRIVATE 4
#define PP_REBIND_MAPS 5
#define PP_REBIND_PHASES 5
static const unsigned pp_rebind_versions[2][PP_REBIND_PHASES]={{1,0,1,1,0},{0,0,1,0,1}};
static unsigned char pp_rebind_byte(unsigned i,unsigned object,unsigned group)
{return (unsigned char)(i*17+object*29+group*31+3);}
