// SPDX-License-Identifier: GPL-2.0-only
#ifdef NAMED_ALIAS_EXTRA
#if NAMED_ALIAS_EXTRA == 1
const char *literal_only(void){return "anonymous only";} const char *literal_conflict(void){return "different only";}
#else
const char *literal_again(void){return "anonymous only";}
#endif
#else
typedef unsigned long word;
static const char states[]="\021\123\311\143";
static const char extra[]={3,7,19,29};
const char *literal_alias(void){return "\021\123\311\143";}
const unsigned short *literal_wide(void){return u"wide literal";}
const char *literal_extent(void){return "extent only";} const char *extent_peer(void){return "a different extent";}
word alias_step(word x){return (unsigned char)states[x&3]+(unsigned char)extra[x&3];}
#ifdef NAMED_ALIAS_EXECUTABLE
int main(void){return alias_step(0);}
#endif

#endif
