// SPDX-License-Identifier: GPL-2.0-only
// Private immutable strings. The OS must supply the real lifetime/extent contract.
typedef unsigned int u32;
struct cursor { u32 input, reject, phase, byte; };
enum { OUTER, INNER, DONE };
// Return -1 while pending, -2 for an invalid diagnostic cursor, else answer.
// Extent refusal is a fixture safety check, never a Linux strcspn result.
static int action(struct cursor *c, const unsigned char *s,
                  const unsigned char *r, u32 extent, int keep_inner) {
 if(c->phase==DONE)return (int)c->input;
 if(c->phase==OUTER) {
  if(c->input>=extent)return -2;
  c->byte=s[c->input];
  if(!c->byte){c->phase=DONE;return (int)c->input;}
  if(!keep_inner)c->reject=0;
  c->phase=INNER;return -1;
 }
 if(c->phase!=INNER || c->reject>=extent)return -2;
 unsigned char b=r[c->reject];
 if(b==c->byte){c->phase=DONE;return (int)c->input;}
 if(!b){++c->input;c->phase=OUTER;return -1;}
 ++c->reject;return -1;
}
