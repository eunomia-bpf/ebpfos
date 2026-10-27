// SPDX-License-Identifier: GPL-2.0-only
/* Measurement only: ordinary libbpf fentry links onto the JIT global methods. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct observer {struct bpf_object *object;struct bpf_link *link;int map;char log[65536];};
void component_observer_close(struct observer *observer)
{
 if (!observer) return;
 bpf_link__destroy(observer->link);bpf_object__close(observer->object);free(observer);
}
int component_observer_open(int target, const char *function, const char *path,
                            const char *log, struct observer **out)
{
 struct observer *observer = calloc(1,sizeof(*observer));int error;
 if (!observer) return -ENOMEM;
 observer->object = bpf_object__open_file(path,NULL);
 error = libbpf_get_error(observer->object);if (error) {observer->object = NULL;goto fail;}
 struct bpf_program *program = bpf_object__find_program_by_name(observer->object,"count_calls");
 if (!program) {error = -ENOENT;goto fail;}
 error = bpf_program__set_attach_target(program,target,function);if (error) goto fail;
 bpf_program__set_log_buf(program,observer->log,sizeof(observer->log));
 bpf_program__set_log_level(program,2);
 error = bpf_object__load(observer->object);
 if (log) {
  FILE *file = fopen(log,"w");
  if (file) {fwrite(observer->log,1,strlen(observer->log),file);fclose(file);}
 }
 if (error) goto fail;
 observer->link = bpf_program__attach_trace(program);
 error = libbpf_get_error(observer->link);if (error) {observer->link = NULL;goto fail;}
 observer->map = bpf_object__find_map_fd_by_name(observer->object,"counts");
 if (observer->map < 0) {error = observer->map;goto fail;}
 *out = observer;return 0;
fail:
 component_observer_close(observer);return error;
}
int component_observer_count(struct observer *observer, uint64_t *count)
{uint32_t key = 0;return bpf_map_lookup_elem(observer->map,&key,count);}
