// SPDX-License-Identifier: GPL-2.0-only
#include "state_contract.h"
#include <errno.h>
#include <string.h>

static int fail(struct rt_state_error *out, const char *object,
                const char *field, const char *reason)
{
 if (out) *out = (struct rt_state_error){object, field, reason};
 errno = EPROTO;return -1;
}
static int text_equal(const char *a, const char *b)
{ return a && b && !strcmp(a, b); }
static int valid(const struct rt_state_contract *c, struct rt_state_error *out)
{
 if (!c || !c->object || !*c->object || !c->layout || !*c->layout ||
     !c->protocol || !*c->protocol || (c->count && !c->fields))
  return fail(out, NULL, NULL, "missing contract");
 for (size_t i = 0; i < c->count; i++) {
  const struct rt_state_field *f = &c->fields[i];
  if (!f->name || !*f->name || !f->meaning || !*f->meaning ||
      !f->bits || f->bits > 64 || f->bits % 8 ||
      f->accept_min > f->accept_max ||
      (f->bits < 64 && f->accept_max >= (UINT64_C(1) << f->bits)) ||
      (f->writes != 0 && f->writes != 1) ||
      (f->writes && (f->write_min > f->write_max ||
       (f->bits < 64 && f->write_max >= (UINT64_C(1) << f->bits)))))
   return fail(out, c->object, f->name, "invalid field interval");
  for (size_t j = 0; j < i; j++) {
   const struct rt_state_field *g = &c->fields[j];
   if (!strcmp(f->name, g->name) ||
       ((uint64_t)f->offset < (uint64_t)g->offset + g->bits / 8 &&
        (uint64_t)g->offset < (uint64_t)f->offset + f->bits / 8))
    return fail(out, c->object, f->name, "overlapping fields");
  }
 }
 return 0;
}
static int within(const struct rt_state_field *writer, const struct rt_state_field *reader)
{
 return !writer->writes || (reader->accept_min <= writer->write_min &&
                            writer->write_max <= reader->accept_max);
}
int rt_state_compatible(const struct rt_state_contract *a,
 const struct rt_state_contract *b, struct rt_state_error *out)
{
 if (out) *out = (struct rt_state_error){};
 if (valid(a, out) || valid(b, out)) return -1;
 if (!text_equal(a->object, b->object) || !text_equal(a->layout, b->layout))
  return fail(out, a->object, NULL, "shared layout differs");
 if (!text_equal(a->protocol, b->protocol))
  return fail(out, a->object, NULL, "entry protocol differs");
 if (a->count != b->count) return fail(out, a->object, NULL, "field domain differs");
 for (size_t i = 0; i < a->count; i++) {
  const struct rt_state_field *f = &a->fields[i], *g = &b->fields[i];
  if (!text_equal(f->name, g->name) || f->offset != g->offset || f->bits != g->bits)
   return fail(out, a->object, f->name, "field representation differs");
  if (!text_equal(f->meaning, g->meaning))
   return fail(out, a->object, f->name, "field meaning differs");
  if (!within(f, f) || !within(g, g) || !within(f, g) || !within(g, f))
   return fail(out, a->object, f->name, "writer leaves peer invariant");
  /* Original live states must satisfy the added peer without a data read.
   * Requiring the same accepted envelope proves both directions statically. */
  if (f->accept_min != g->accept_min || f->accept_max != g->accept_max)
   return fail(out, a->object, f->name, "initial invariant differs");
 }
 return 0;
}
