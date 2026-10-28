#define _GNU_SOURCE
#include "plugin.h"
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

struct request_batch {
 plugin_call call;
 struct plugin_cells cells;
 pthread_barrier_t *start;
 unsigned long long versions, values;
};
static void *requests(void *data)
{
 struct request_batch *batch = data;
 pthread_barrier_wait(batch->start);
 for (unsigned i = 0; i < 10000; ++i) {
  uint64_t result = batch->call(&batch->cells);
  batch->versions += result >> 32;
  batch->values += result & 0xffffffffu;
 }
 return NULL;
}
int main(int argc, char **argv)
{
 if (argc != 3) return 2;
 void *old = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
 void *new = dlopen(argv[2], RTLD_NOW | RTLD_LOCAL);
 if (!old || !new) { fprintf(stderr, "%s\n", dlerror()); return 2; }
 plugin_call versions[2] = { (plugin_call)dlsym(old, "plugin_request"), (plugin_call)dlsym(new, "plugin_request") };
 if (!versions[0] || !versions[1]) return 2;
 _Atomic unsigned shared = 0, tenant[2] = {11, 22};
 const unsigned selection[3][2] = {{0,1},{1,1},{0,1}};
 for (unsigned phase = 0; phase < 3; ++phase) {
  pthread_barrier_t start;
  if (pthread_barrier_init(&start, NULL, 2)) return 2;
  struct request_batch batches[2] = {0};
  pthread_t threads[2];
  for (unsigned t = 0; t < 2; ++t) {
   batches[t].call = versions[selection[phase][t]];
   batches[t].cells = (struct plugin_cells){ &shared, &tenant[t] };
   batches[t].start = &start;
   if (pthread_create(&threads[t], NULL, requests, &batches[t])) return 2;
  }
  for (unsigned t = 0; t < 2; ++t) {
   if (pthread_join(threads[t], NULL)) return 2;
   if (batches[t].versions != 10000ull * (selection[phase][t] + 1) ||
       batches[t].values != 10000ull * (t ? 22 : 11)) return 1;
  }
  pthread_barrier_destroy(&start);
  if (atomic_load(&shared) != 1) return 1;
  printf("plugin phase=%u tenant10_version=%u tenant20_version=%u shared=1 private=11,22\n",
         phase, selection[phase][0]+1, selection[phase][1]+1);
 }
 /* Both code objects remain resident through the return to the old version. */
 dlclose(new); dlclose(old);
 puts("plugin: concurrent direct-memory calls and retained rollback passed");
 return 0;
}
