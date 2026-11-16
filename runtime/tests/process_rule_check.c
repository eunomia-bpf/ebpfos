// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/kernel_rule.h"
#include "../link/entry_bpf.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

struct client { int request[2], reply[2];pid_t pid; };
static void *thread_query(void *result)
{ *(long *)result = syscall(SYS_getpgid, 0);return NULL; }
static void spawn(struct client *client)
{
 assert(!pipe(client->request) && !pipe(client->reply));
 client->pid = fork();assert(client->pid >= 0);
 if (!client->pid) {
  assert(!setpgid(0, 0));
  char command;
  while (read(client->request[0], &command, 1) == 1 && command != 'X') {
   long result[2] = {syscall(SYS_getpgid, 0), 0};pthread_t thread;
   assert(!pthread_create(&thread, NULL, thread_query, &result[1]));
   assert(!pthread_join(thread, NULL));
   assert(write(client->reply[1], result, sizeof(result)) == sizeof(result));
  }
  _exit(0);
 }
}
static void query(struct client *client, long expected)
{
 long result[2];assert(write(client->request[1], "Q", 1) == 1);
 assert(read(client->reply[0], result, sizeof(result)) == sizeof(result));
 assert(result[0] == expected && result[1] == expected);
}
static void stop(struct client *client)
{
 int status;assert(write(client->request[1], "X", 1) == 1);
 assert(waitpid(client->pid, &status, 0) == client->pid && status == 0);
}
int main(void)
{
 struct client selected, peer;spawn(&selected);spawn(&peer);
 query(&selected, selected.pid);query(&peer, peer.pid);
 long session = syscall(SYS_getsid, 0);
 assert(session != selected.pid && session != peer.pid);
 struct btf *types = btf__load_vmlinux_btf();assert(types);
 int target = btf__find_by_name_kind(types, "__x64_sys_getpgid", BTF_KIND_FUNC);
 int replacement = btf__find_by_name_kind(types, "__x64_sys_getsid", BTF_KIND_FUNC);
 assert(target > 0 && replacement > 0);
 int body = rt_native_program_load(0, replacement, "process_control");assert(body >= 0);
 struct bpf_kernel_rule_function function = {.btf_id=target,.prog_fd=body};
 struct bpf_kernel_rule_version version = {.function_count=1,.function_btf_ids=(uintptr_t)&function};
 char log[65536] = {};
 int link = rt_process_rule_create(selected.pid, &version, 1, 0, log, sizeof(log));
 if (link < 0) {perror("process rule");fputs(log, stderr);return 1;}
 query(&selected, session);query(&peer, peer.pid);
 assert(!bpf_link_detach(link));close(link);
 query(&selected, selected.pid);query(&peer, peer.pid);
 stop(&selected);stop(&peer);close(body);btf__free(types);
 puts("process selection, peer isolation, thread inheritance and withdrawal passed; staged Native body");
 return 0;
}
