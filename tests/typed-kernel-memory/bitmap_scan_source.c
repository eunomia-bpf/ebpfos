// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Every selected source index contributes, in order, to the returned trace.
#ifndef BITMAP_INITIAL_CURSOR
#define BITMAP_INITIAL_CURSOR 0
#endif
__attribute__((noinline)) unsigned long bitmap_scan(unsigned long word) {
  unsigned long cursor=BITMAP_INITIAL_CURSOR,trace=0;
  do {
    unsigned long remaining=(word&255)&(~0UL<<cursor);
    // Retain the source's early exit as an observable result as well as
    // every selected bit. Reaching the last bit uses the ordinary exit.
    if (!remaining)return trace | (1UL<<63);
    unsigned long bit=__builtin_ctzl(remaining);
    trace=trace*9+bit+1;
    cursor=bit+1;
#ifdef NARROW_BITMAP_CURSOR
    // Mirrors the source's narrowed cursor without changing its valid range:
    // the filtered word limits bit+1 to eight, which four bits retain.
    cursor&=15;
#endif
  } while(cursor<8);
  return trace;
}
