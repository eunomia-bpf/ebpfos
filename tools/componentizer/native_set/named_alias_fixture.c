// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
static const char states[]="\021\123\311\143";
static const char extra[]={3,7,19,29};
const char *literal_alias(void){return "\021\123\311\143";}
word alias_step(word x){return (unsigned char)states[x&3]+(unsigned char)extra[x&3];}
#ifdef NAMED_ALIAS_EXECUTABLE
int main(void){return alias_step(0);}
#endif
