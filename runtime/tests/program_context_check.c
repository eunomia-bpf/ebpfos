// SPDX-License-Identifier: GPL-2.0-only
#define main image_link_main
#include "../link/image_link.c"
#undef main
#include <assert.h>
#include <linux/if_ether.h>

struct observed {
 unsigned type, attach, flags, target;
 unsigned calls;
 bool no_sleep;
};
static int observe(struct bpf_program *program, struct bpf_prog_load_opts *opts, long cookie)
{
 struct observed *out = (void *)cookie;
 if (out->no_sleep) opts->prog_flags &= ~BPF_F_SLEEPABLE;
 *out = (struct observed){bpf_program__type(program), opts->expected_attach_type,
                          opts->prog_flags, opts->attach_btf_id, out->calls + 1, out->no_sleep};
 return 0;
}
static void write_log(const char *name, const char *log)
{
 char path[256];snprintf(path,sizeof(path),"/output/%s.verifier",name);
 FILE *file = fopen(path,"w");assert(file);fputs(log,file);fclose(file);
}
static void execution(int fd, const char *name)
{
 if (!strcmp(name,"task_entry")) {
  unsigned long input[] = {35};
  struct bpf_test_run_opts opts = {.sz=sizeof(opts),.ctx_in=input,.ctx_size_in=sizeof(input)};
  assert(!bpf_prog_test_run_opts(fd,&opts));assert(opts.retval==42);
 }
 if (!strcmp(name,"packet_entry") || !strcmp(name,"socket_entry")) {
  unsigned char packet[64]={0x42};
  struct bpf_test_run_opts opts={.sz=sizeof(opts),.data_in=packet,.data_size_in=sizeof(packet)};
  assert(!bpf_prog_test_run_opts(fd,&opts));
  /* Socket test-run removes the Ethernet header before the filter. */
  assert(opts.retval==(!strcmp(name,"packet_entry") ? XDP_PASS : sizeof(packet)-ETH_HLEN+137));
 }
}
static int single(const char *path, const char *name, bool no_sleep, bool component, bool bad_field)
{
 char log[1<<20] = {};
 struct bpf_object *object = bpf_object__open_file(path,NULL);assert(!libbpf_get_error(object));
 struct bpf_program *program, *selected = NULL;
 bpf_object__for_each_program(program,object) {
  bool keep = !strcmp(bpf_program__name(program),name);
  assert(!bpf_program__set_autoload(program,keep));
  if (keep) selected=program;
 }
 assert(selected);
 struct observed actual = {.no_sleep=no_sleep};
 assert(!bpf_program__set_flags(selected,component ? BPF_F_EBPFOS_COMPONENT : 0));
 struct bpf_ebpfos_field_access invalid_field = {};
 if (bad_field) assert(!bpf_program__set_ebpfos_field_accesses(selected,&invalid_field,1));
 assert(!bpf_program__set_prepare_load_fn(selected,observe,(long)&actual));
 if (!strcmp(name,"native_entry"))assert(!bpf_program__set_attach_target(selected,0,"nr_running"));
 assert(!bpf_program__set_log_buf(selected,log,sizeof(log)));
 assert(!bpf_program__set_log_level(selected,4));
 int rc = bpf_object__load(object);
 write_log(name,log);
 printf("single,%s,%d,%u,%u,%u,%u,%u\n",name,rc,actual.type,actual.attach,
        actual.flags,actual.target,actual.calls);
 if (!rc) {
  execution(bpf_program__fd(selected),name);
  struct observed first=actual;
  struct bpf_prog_load_opts clone_opts = {.sz=sizeof(clone_opts),.log_buf=log,
   .log_size=sizeof(log),.log_level=4};
  int fd=bpf_program__clone(selected,&clone_opts);
  assert(fd>=0);assert(actual.calls==2);
  assert(actual.type==first.type && actual.attach==first.attach &&
         actual.flags==first.flags && actual.target==first.target);
  execution(fd,name);close(fd);
  assert(!bpf_program__set_prepare_load_fn(selected,NULL,0));
  fd=bpf_program__clone(selected,&clone_opts);
  assert(fd>=0 && actual.calls==2);
  execution(fd,name);close(fd);
 }
 bpf_object__close(object);return 0;
}
int main(int argc, char **argv)
{
 assert(argc>=3);setvbuf(stdout,NULL,_IOLBF,0);
 int handler = libbpf_register_prog_handler("component/",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,NULL);
 assert(handler>=0);
 if (argc==4 || argc==5) {
  assert(argc==4 || !strcmp(argv[4],"no-sleep") || !strcmp(argv[4],"stock") || !strcmp(argv[4],"bad-field"));
  return single(argv[2],argv[3],argc==5 && !strcmp(argv[4],"no-sleep"),
                argc==4 || strcmp(argv[4],"stock"),
                argc==5 && !strcmp(argv[4],"bad-field"));
 }
 assert(!strcmp(argv[1],"bundle"));
 /* Do not leave the reference handler shadowing the production handler. */
 assert(!libbpf_unregister_prog_handler(handler));
 assert(!read_plan(argv[2]));
 struct object *object = objects;assert(object && !object->next);
 int rc = load_object(object);
 for(size_t i=0;i<count;++i) {
  struct entry *entry=&entries[i];
  printf("bundle,%s,%d,%u,%u,%u,%u,%u\n",entry->program,rc,entry->program_type,
    entry->attach_type,entry->program_flags,entry->attach_id,entry->tier);
  write_log(entry->program,entry->rejection ?: entry->verification ?: "");
  if(!rc && entry->tier==BPF_PROG_TIER_VERIFIED)execution(entry->fd,entry->program);
 }
 bpf_object__close(object->bpf);return rc ? 1 : 0;
}
