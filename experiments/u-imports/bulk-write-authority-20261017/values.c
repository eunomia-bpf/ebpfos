// SPDX-License-Identifier: GPL-2.0-only
// The complete representation is initialized, including scalar tail padding.
typedef unsigned long word;
struct load_weight { word weight;unsigned inv_weight; };
__attribute__((noinline)) unsigned copy_words(struct load_weight *p,word a,word b) {
 if(!p)return ~0U;
 struct load_weight source;word words[2]={a^0x8f42d35a09c61be7UL,b+0x13679bdf02468aceUL};
 __builtin_memcpy(&source,words,sizeof(source));
 __builtin_memcpy(p,&source,sizeof(*p));
 word tail=b^0xe19307ac5b2468dfUL;
 if(a&2)__builtin_memcpy((char *)p+8,&tail,8);
 return (unsigned)(p->weight^p->inv_weight);
}
#ifndef NATIVE
__attribute__((section("syscall"))) unsigned update_entry(word *input) {
 struct {volatile word before;struct load_weight cell;volatile word after;} value;
 value.before=input[0]^0x1020304050607080UL;value.after=input[1]^0x8877665544332211UL;
 word words[2]={input[0],input[1]};__builtin_memcpy(&value.cell,words,sizeof(value.cell));
 unsigned result=~0U;if(input[2]&1)result=copy_words(&value.cell,input[0]^input[1],input[1]);
 __builtin_memcpy(words,&value.cell,sizeof(value.cell));
 input[22]=words[0];input[23]=words[1];input[24]=value.before;input[25]=value.after;return result;
}
char bulk_copy_license[] __attribute__((section("license")))="GPL";
#endif
