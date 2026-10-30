// SPDX-License-Identifier: GPL-2.0-only
/* Use production verifier-first loading and compiler frame records. */
#define main native_result_image_link_main
#include "../link/image_link.c"
#undef main
#include "native_result_control.h"

int main(int argc, char **argv)
{
  if (argc != 2 || read_plan(argv[1]) || count != 1) return 2;
  for (struct object *object = objects; object; object = object->next) {
    object->load_type = BPF_PROG_TYPE_SYSCALL;
    if (load_object(object)) return 3;
  }
  puts("tier,matched");
  for (unsigned n = 0; n < 4096; n++) {
    struct result_context context = { n, { n * 17UL, ~n, n ^ 31, n + 7 } };
    unsigned expected = native_result_case(&context);
    struct bpf_test_run_opts run = {
      .sz = sizeof(run), .ctx_in = &context, .ctx_size_in = sizeof(context)
    };
    if (bpf_prog_test_run_opts(entries[0].fd, &run) || run.retval != expected) {
      fprintf(stderr, "input=%u expected=%u actual=%u\n", n, expected, run.retval);
      return 4;
    }
  }
  printf("%s,1\n", entries[0].tier == BPF_PROG_TIER_VERIFIED ? "verified" : "trusted");
  return 0;
}
