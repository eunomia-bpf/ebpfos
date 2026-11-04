// SPDX-License-Identifier: GPL-2.0-only
#ifdef NAMED_ALIAS_EXTRA
#if NAMED_ALIAS_EXTRA == 1
const char *literal_only(void){return "anonymous only";} const char *literal_conflict(void){return "different only";}
#define SHARED_NAME header_one
#else
const char *literal_again(void){return "anonymous only";}
#define SHARED_NAME header_two
#endif
const char *SHARED_NAME(void){return "shared source";}
#else
typedef unsigned long word;
static const char states[]="\021\123\311\143";
static const char extra[]={3,7,19,29};
const char *literal_alias(void){return "\021\123\311\143";}
const unsigned short *literal_wide(void){return u"wide literal";}
const char *literal_extent(void){return "extent only";} const char *extent_peer(void){return "a different extent";}
static const char *literal_table[]={"first slot","other slot"};
const char *literal_index(unsigned i){return literal_table[i&1];}
word alias_step(word x){return (unsigned char)states[x&3]+(unsigned char)extra[x&3];}
#ifdef NAMED_ALIAS_EXECUTABLE
int main(void){return alias_step(0);}
#endif

#endif
