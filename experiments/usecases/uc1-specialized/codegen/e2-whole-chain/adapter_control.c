// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the existing component loader's table-only, normal load path. */
#include <stdio.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include "../../../../../runtime/link/component_version.h"

int main(int argc, char **argv)
{
 if (argc != 5) return 2;
 const char *entry = argv[2], *field = argv[4];
 struct rt_component_version *version = NULL;
 int error = rt_component_version_open(argv[1], &entry, 1, &entry, 1, &version);
 printf("open,%d\n", error);
 if (!error) {
  error = rt_component_version_add_target(version, entry, NULL);
  printf("table-only,%d\n", error);
 }
 if (!error) {
  error = rt_component_version_add_table_fields(version, argv[3], &field, &entry, 1);
  printf("table-binding,%d\n", error);
 }
 if (!error) {
  error = rt_component_version_load(version, "/output/verifier", NULL);
  printf("normal-load,%d\n", error);
 }
 if (!error) {
  struct bpf_prog_info info = {};
  __u32 size = sizeof(info);
  int fd = rt_component_version_program(version, 0);
  error = bpf_prog_get_info_by_fd(fd, &info, &size);
  printf("program-info,%d,tier,%u\n", error, info.tier);
 }
 rt_component_version_close(version);
 return error ? 1 : 0;
}
