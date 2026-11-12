// SPDX-License-Identifier: GPL-2.0-only
// The same C state transitions are compiled separately for the native oracle.
typedef int encoded_word;
static encoded_word ordinary;
static int inverse=1;
static int offset=10;
static int negative=-3;
static int wide;
__attribute__((noinline)) void encoded_first(void)
{
 ordinary=0;inverse=1;offset=10;negative=-3;wide=0;
}
__attribute__((noinline)) void encoded_second(void)
{
 ordinary=1;inverse=0;offset=20;negative=17;wide=10000;
}
__attribute__((noinline)) int encoded_read(void)
{ return ordinary+inverse*3+offset*5+negative*7+wide*11; }
__attribute__((noinline)) int encoded_step(unsigned x)
{ if(x&1)encoded_second();else encoded_first();return encoded_read(); }
#ifdef ENCODED_EXECUTABLE
int main(void) { return encoded_step(0); }
#endif
