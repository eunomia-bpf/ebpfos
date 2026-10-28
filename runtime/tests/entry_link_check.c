// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/btf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/mount.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdint.h>
#include "../link/entry_bpf.h"
static FILE *table;
static unsigned int assertions;
static void check(const char *name, long actual, long expected)
{
 fprintf(table, "%s,%ld,%ld,%u\n", name, expected, actual, actual == expected);
 fflush(table);
 if (actual != expected) {fprintf(stderr, "%s: expected %ld got %ld errno %d\n", name, expected, actual, errno);exit(1);}
 ++assertions;
}
static long result(int rc) { return rc < 0 ? -errno : rc; }
static int module_btf(void)
{
 uint32_t id = 0;
 while (!bpf_btf_get_next_id(id, &id)) {
  struct bpf_btf_info info = {};
  char name[128];uint32_t len = sizeof(info);
  int fd = bpf_btf_get_fd_by_id(id);
  if (fd < 0) continue;
  info.name = (uintptr_t)name;info.name_len = sizeof(name);
  if (!bpf_btf_get_info_by_fd(fd, &info, &len) && !strcmp(name, "entry_link_fixture")) return fd;
  close(fd);
 }
 return -1;
}
static void probe(long a, long b)
{
 char text[64] = {};long x = -1, y = -1;
 int fd = open("/proc/entry_link_probe", O_RDONLY);
 check("probe_open", fd >= 0, 1);
 check("probe_read", read(fd, text, sizeof(text)) > 0, 1);close(fd);
 check("probe_parse", sscanf(text, "%ld,%ld", &x, &y), 2);
 check("body_a", x, a);check("body_b", y, b);
}
static void parameter(const char *name, const char *value)
{
 char path[128];snprintf(path, sizeof(path), "/sys/module/entry_link_fixture/parameters/%s", name);
 int fd = open(path, O_WRONLY);check("parameter_open", fd >= 0, 1);
 check("parameter_write", write(fd, value, strlen(value)), strlen(value));close(fd);
}
static int ready(void)
{
 char text[16] = {};int fd = open("/sys/module/entry_link_fixture/parameters/ready", O_RDONLY);
 if (fd < 0) return -1;
 int n = read(fd, text, sizeof(text));close(fd);return n > 0 ? atoi(text) : -1;
}
static int text_controls(void)
{ return access("/sys/module/entry_link_fixture/parameters/text_test", F_OK) == 0; }
static void text_action(int action,long expected)
{
 char value[16],text[32]={};snprintf(value,sizeof(value),"%d",action);parameter("text_test",value);
 int fd=open("/sys/module/entry_link_fixture/parameters/text_result",O_RDONLY);check("text_result_open",fd>=0,1);check("text_result_read",read(fd,text,sizeof(text)-1)>0,1);close(fd);check("text_owner_result",strtol(text,NULL,10),expected);
}
static struct bpf_link_info inspect(int fd, uint32_t *targets, uint32_t *programs, uint32_t count)
{
 struct bpf_link_info info = {};uint32_t length = sizeof(info);
 info.entry.count = count;info.entry.target_btf_ids = (uintptr_t)targets;info.entry.prog_ids = (uintptr_t)programs;
 check("link_info", result(bpf_link_get_info_by_fd(fd, &info, &length)), 0);
 check("link_type", info.type, BPF_LINK_TYPE_ENTRY);return info;
}
#ifdef BPF_F_TRUSTED_KERNEL
static int trusted_prepare(struct bpf_program *prog, struct bpf_prog_load_opts *opts, long unused)
{
 /* These arithmetic fixture functions have no stack objects or spills. */
 static const uint32_t frames[16] = {};
 if (opts->func_info_cnt > sizeof(frames)/sizeof(frames[0])) return -E2BIG;
 opts->trusted_stack_sizes = frames;opts->trusted_stack_size_cnt = opts->func_info_cnt;
 return 0;
}
#endif
int main(int argc, char **argv)
{
 int trusted = argc > 1 && !strcmp(argv[1], "--trusted");
 struct btf *base = btf__parse("/sys/kernel/btf/vmlinux", NULL);
 struct btf *types = btf__parse_split("/sys/kernel/btf/entry_link_fixture", base);
 int btffd = module_btf(), progs[5], first[2], second[2], bad[2], link, other;
 uint32_t targets[2], observed[2], ids[2], old_ids[2];
 const char *names[] = {"entry_version_a1", "entry_version_b1", "entry_version_a2", "entry_version_b2", "entry_bad_version"};
 table = fopen("/output/entry-link.csv", "w");if (!table) return 2;
 fprintf(table, "check,expected,actual,passed\n");
 check("base_btf", libbpf_get_error(base), 0);check("module_btf", libbpf_get_error(types), 0);check("module_fd", btffd >= 0, 1);
 targets[0] = btf__find_by_name_kind(types, "entry_target_a", BTF_KIND_FUNC);
 targets[1] = btf__find_by_name_kind(types, "entry_target_b", BTF_KIND_FUNC);
 check("target_a", (int)targets[0] > 0, 1);check("target_b", (int)targets[1] > 0, 1);
 probe(8, 11);
 for (int i = 0; i < 5; ++i) {
  int type = btf__find_by_name_kind(types, names[i], BTF_KIND_FUNC);
  struct bpf_prog_info info = {};uint32_t len = sizeof(info);
  check("version_type", type > 0, 1);
  progs[i] = rt_native_program_load(btffd, type, names[i] + 6);
  check("native_load", progs[i] >= 0, 1);
  check("native_info", result(bpf_prog_get_info_by_fd(progs[i], &info, &len)), 0);
  check("native_type", info.type, BPF_PROG_TYPE_NATIVE);
  check("not_verified", info.verified_insns, 0);check("not_jited", info.jited_prog_len, 0);
  check("native_btf_id", info.attach_btf_id, type);
  if (i < 2) old_ids[i] = info.id;
 }
 int empty = rt_native_program_load(btffd, btf__find_by_name_kind(types, names[0], BTF_KIND_FUNC), NULL);
 check("empty_name_load", empty >= 0, 1);
 struct bpf_prog_info empty_info = {};uint32_t empty_len = sizeof(empty_info);
 check("empty_name_info", result(bpf_prog_get_info_by_fd(empty, &empty_info, &empty_len)), 0);
 close(empty);
 check("bad_name_refused", result(rt_native_program_load(btffd, targets[0], "bad name")), -EINVAL);
 check("bad_type_refused", result(rt_native_program_load(btffd, 0, "bad_id")), -EINVAL);
 first[0] = progs[0];first[1] = progs[1];second[0] = progs[2];second[1] = progs[3];bad[0] = progs[2];bad[1] = progs[4];
 union bpf_attr run = {};run.test.prog_fd = progs[0];
 check("native_test_run_refused", result(syscall(__NR_bpf, BPF_PROG_TEST_RUN, &run, sizeof(run))), -524); /* Stock kernel ENOTSUPP. */
 check("bad_final_create", result(rt_entry_link_create(btffd, targets, bad, 2)), -EPROTOTYPE);probe(8, 11);
 uint32_t repeated[] = {targets[0], targets[0]};
 check("duplicate_targets", result(rt_entry_link_create(btffd, repeated, first, 2)), -EINVAL);probe(8, 11);
 if (text_controls()) {
  text_action(1,0);check("existing_kprobe_owner",result(rt_entry_link_create(btffd,targets,first,2)),-EBUSY);text_action(2,0);
  text_action(3,0);check("existing_ftrace_owner",result(rt_entry_link_create(btffd,targets,first,2)),-EBUSY);text_action(4,0);text_action(7,0);
 }
 link = rt_entry_link_create(btffd, targets, first, 2);check("create", link >= 0, 1);probe(108, 211);
 if (text_controls()) {
  text_action(8,0);text_action(9,-EBUSY);text_action(4,0);
  text_action(1,-EBUSY);text_action(3,-EBUSY);
  text_action(5,0);text_action(6,-EBUSY);text_action(4,0);
 }
 struct bpf_link_info info = inspect(link, observed, ids, 2);
 check("member_count", info.entry.count, 2);check("initial_revision", info.entry.revision, 1);
 check("member_a", observed[0], targets[0]);check("member_b", observed[1], targets[1]);
 check("program_a", ids[0], old_ids[0]);check("program_b", ids[1], old_ids[1]);
 check("owner_conflict", result(rt_entry_link_create(btffd, targets, second, 2)), -EBUSY);
 check("partial_update", result(rt_entry_link_update(link, second, first, 1)), -EINVAL);probe(108, 211);
 check("bad_final_update", result(rt_entry_link_update(link, bad, first, 2)), -EPROTOTYPE);probe(108, 211);
 check("stale_update", result(rt_entry_link_update(link, second, second, 2)), -EPERM);probe(108, 211);
 check("update", result(rt_entry_link_update(link, second, first, 2)), 0);probe(1008, 2011);
 info = inspect(link, observed, ids, 2);check("next_revision", info.entry.revision, 2);
 check("rollback_update", result(rt_entry_link_update(link, first, second, 2)), 0);probe(108, 211);
 pid_t unpriv = fork();
 if (!unpriv) {
  if (setuid(65534)) _exit(3);
  int rc = rt_native_program_load(btffd, targets[0], "denied");int one = rc < 0 && errno == EPERM;
  rc = rt_entry_link_update(link, second, first, 2);
  _exit(one && rc < 0 && errno == EPERM ? 0 : 4);
 }
 check("privilege_child", unpriv > 0, 1);
 static char verifier_log[2][65536];
#ifdef BPF_F_TRUSTED_KERNEL
 if (trusted) {
  struct libbpf_prog_handler_opts handler = { .sz = sizeof(handler), .prog_prepare_load_fn = trusted_prepare };
  check("trusted_handler",libbpf_register_prog_handler("socket",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&handler)>=0,1);
 }
#else
 check("trusted_tier_available",trusted,0);
#endif
 struct bpf_object *object = bpf_object__open_file("/versions.o", NULL);
 check("bpf_object_open", libbpf_get_error(object), 0);
 struct bpf_program *programs[2] = {
  bpf_object__find_program_by_name(object, "load_a"),
  bpf_object__find_program_by_name(object, "load_b")};
 const char *attach[] = {"entry_target_a", "entry_target_b"};
 for (int i = 0; i < 2; ++i) {
  check("bpf_program_present", programs[i] != NULL, 1);
  bpf_program__set_type(programs[i], BPF_PROG_TYPE_TRACING);
  bpf_program__set_expected_attach_type(programs[i], BPF_TRACE_REPLACE);
  unsigned int flags = BPF_F_EBPFOS_COMPONENT;
#ifdef BPF_F_TRUSTED_KERNEL
  if (trusted) flags |= BPF_F_TRUSTED_KERNEL;
#endif
  bpf_program__set_flags(programs[i], flags);
  bpf_program__set_log_buf(programs[i], verifier_log[i], sizeof(verifier_log[i]));
  bpf_program__set_log_level(programs[i], 2);
  check("bpf_attach_target", bpf_program__set_attach_target(programs[i], 0, attach[i]), 0);
 }
 int loaded = bpf_object__load(object);
 for (int i = 0; i < 2; ++i) {
  char path[64];snprintf(path, sizeof(path), "/output/verifier-%d.log", i);
  FILE *verifier = fopen(path, "w");
  if (verifier) {fwrite(verifier_log[i], 1, strnlen(verifier_log[i], sizeof(verifier_log[i])), verifier);fclose(verifier);}
 }
 check(trusted ? "trusted_load_and_jit" : "bpf_verify_and_jit", loaded, 0);
#ifdef BPF_F_TRUSTED_KERNEL
 for (int i=0;i<2;++i) {
  struct bpf_prog_info state = {};uint32_t length=sizeof(state);
  check("BPF_tier_info",result(bpf_prog_get_info_by_fd(bpf_program__fd(programs[i]),&state,&length)),0);
  check("BPF_tier",state.tier,trusted ? BPF_PROG_TIER_TRUSTED : BPF_PROG_TIER_VERIFIED);
  if (trusted) check("trusted_has_no_proof",state.verified_insns,0);
 }
#endif
#ifdef BPF_F_TRUSTED_KERNEL
 if (trusted) {
  struct bpf_object *pointer=bpf_object__open_file("/pointer.o",NULL);check("pointer_object",libbpf_get_error(pointer),0);
  struct bpf_program *program=bpf_object__find_program_by_name(pointer,"load_pointer");check("pointer_program",program!=NULL,1);
  bpf_program__set_type(program,BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
  bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL);
  check("pointer_attach_target",bpf_program__set_attach_target(program,0,"entry_pointer"),0);
  check("pointer_trusted_load",bpf_object__load(pointer),0);
  uint32_t target=btf__find_by_name_kind(types,"entry_pointer",BTF_KIND_FUNC);int program_fd=bpf_program__fd(program);
  int pointer_link=rt_entry_link_create(btffd,&target,&program_fd,1);check("pointer_link",pointer_link>=0,1);
  char text[64]={};long a,b;int identity=0,fd=open("/proc/entry_link_probe",O_RDONLY);check("pointer_observer_open",fd>=0,1);check("pointer_observer_read",read(fd,text,sizeof(text)-1)>0,1);close(fd);
  check("pointer_observer_parse",sscanf(text,"%ld,%ld,%d",&a,&b,&identity),3);check("pointer_identity",identity,1);
  check("pointer_detach",result(bpf_link_detach(pointer_link)),0);close(pointer_link);bpf_object__close(pointer);
 }
#endif
 int verified[2] = {bpf_program__fd(programs[0]), bpf_program__fd(programs[1])};
 int mixed[2] = {first[0], verified[1]};
 FILE *compiled = fopen("/output/bpf-info.csv", "w");
 if (compiled) fprintf(compiled, "member,id,type,verified_insns,jited_prog_len\n");
 for (int i = 0; i < 2; ++i) {
  struct bpf_prog_info compiled_info = {};uint32_t compiled_len = sizeof(compiled_info);
  check("bpf_info", result(bpf_prog_get_info_by_fd(verified[i], &compiled_info, &compiled_len)), 0);
  if (compiled) fprintf(compiled, "%d,%u,%u,%u,%u\n", i, compiled_info.id, compiled_info.type,
   compiled_info.verified_insns, compiled_info.jited_prog_len);
  check("verified_instructions", compiled_info.verified_insns > 0, !trusted);
  check("jited_instructions", compiled_info.jited_prog_len > 0, 1);
 }
 if (compiled) fclose(compiled);
 check("mixed_update", result(rt_entry_link_update(link, mixed, first, 2)), 0);probe(108, 411);
 check("bpf_update", result(rt_entry_link_update(link, verified, mixed, 2)), 0);probe(308, 411);
 check("native_update", result(rt_entry_link_update(link, first, verified, 2)), 0);probe(108, 211);
 int status;check("privilege_wait", waitpid(unpriv, &status, 0), unpriv);check("privilege_refusal", status, 0);
 check("bpffs_mount", result(mount("bpf", "/sys/fs/bpf", "bpf", 0, NULL)), 0);
 check("pin", result(bpf_obj_pin(link, "/sys/fs/bpf/entry")), 0);close(link);
 check("program_pin", result(bpf_obj_pin(progs[0], "/sys/fs/bpf/version")), 0);
 close(progs[0]);close(progs[1]);
 probe(108, 211);
 progs[0] = bpf_obj_get("/sys/fs/bpf/version");
 progs[1] = bpf_prog_get_fd_by_id(old_ids[1]);
 check("program_reopen", progs[0] >= 0 && progs[1] >= 0, 1);
 first[0] = progs[0];first[1] = progs[1];
 check("program_unpin", result(unlink("/sys/fs/bpf/version")), 0);
 probe(108, 211);link = bpf_obj_get("/sys/fs/bpf/entry");check("reopen_pin", link >= 0, 1);
 check("bpftool_programs", system("/bpftool -j prog show > /output/bpftool-prog.json 2>/output/bpftool-prog.err"), 0);
 check("bpftool_links", system("/bpftool -j link show > /output/bpftool-link.json 2>/output/bpftool-link.err"), 0);
 check("bpftool_plain", system("/bpftool link show > /output/bpftool-link.txt 2>/output/bpftool-link-plain.err"), 0);
 check("detach", result(bpf_link_detach(link)), 0);probe(8, 11);
 if (text_controls()) {text_action(1,0);text_action(2,0);text_action(3,0);text_action(4,0);}
 info = inspect(link, observed, ids, 2);check("detached", info.entry.detached, 1);check("unbound_a", ids[0], 0);check("unbound_b", ids[1], 0);
 check("update_detached", result(rt_entry_link_update(link, second, NULL, 2)), -ENOLINK);
 check("unlink_pin", result(unlink("/sys/fs/bpf/entry")), 0);close(link);
 /* An old sleeping frame must keep its program after the final link and
  * program descriptors close, then permit reclamation after returning. */
 bpf_object__close(object);
 parameter("hold", "1");
 link = rt_entry_link_create(btffd, targets, first, 2);check("create_held", link >= 0, 1);
 pid_t child = fork();
 if (!child) {
  close(link);for (int i = 0; i < 5; ++i) close(progs[i]);close(btffd);
  int fd = open("/proc/entry_link_probe", O_RDONLY);char text[64] = {};
  long a = -1, b = -1;int n = read(fd, text, sizeof(text) - 1);close(fd);
  int parsed = sscanf(text, "%ld,%ld", &a, &b);
  FILE *frame = fopen("/output/old-frame.csv", "w");
  if (frame) {fprintf(frame, "old_a,original_b,expected_old_a,expected_original_b\n%ld,%ld,108,11\n", a, b);fclose(frame);}
  _exit(n > 0 && parsed == 2 && a == 108 && b == 11 ? 0 : 5);
 }
 check("held_child", child > 0, 1);
 for (int i = 0; i < 1000 && ready() != 1; ++i) usleep(10000);
 check("old_frame_ready", ready(), 1);
 close(link);for (int i = 0; i < 5; ++i) close(progs[i]);
 probe(8, 11); /* New entries are original while the old call is held. */
 usleep(200000);
 other = bpf_prog_get_fd_by_id(old_ids[0]);check("old_program_retained", other >= 0, 1);if (other >= 0) close(other);
 parameter("hold", "0");check("held_wait", waitpid(child, &status, 0), child);check("old_frame_return", status, 0);
 probe(8, 11);
 int gone = 0;
 for (int i = 0; i < 1000; ++i) {
  other = bpf_prog_get_fd_by_id(old_ids[0]);
  if (other < 0 && errno == ENOENT) {gone = 1;break;}
  if (other >= 0) close(other);
  usleep(10000);
 }
 check("old_program_retired", gone, 1);close(btffd);
 btf__free(types);btf__free(base);
 fprintf(stderr, "entry-link-passed,%u\n", assertions);fclose(table);return 0;
}
