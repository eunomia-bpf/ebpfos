// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long word;
static word words[256]={
 1,255,0x1122334455667788ULL,7,19,23,41,0xfedcba9876543210ULL,
 61,67,73,83,97,101,113,127,
};
__attribute__((noinline)) word array_step(word x)
{
 unsigned index=x&255;word old=words[index];
 words[index]=old+((x>>8)|1);return old;
}
#ifdef STORAGE_ARRAY_EXECUTABLE
int main(void){return array_step(0);}
#endif
