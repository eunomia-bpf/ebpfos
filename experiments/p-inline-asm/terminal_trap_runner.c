/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include "terminal_trap_context.h"
static char verifier_log[4 * 1024 * 1024];
int main(int argc, char **argv)
{
 int native = argc == 2 && !strcmp(argv[1], "--native");
 int load_only = argc == 2 && !strcmp(argv[1], "--load-only");
 int program_fd = -1, device, status;
 struct bpf_object *object = NULL;
 setvbuf(stdout, NULL, _IONBF, 0);
 if (argc != 1 && !native && !load_only)
  return 2;
 if (!native) {
  LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_level = 1);
  struct bpf_program *program;
  struct bpf_prog_info info = {};
  unsigned size = sizeof(info);
  object = bpf_object__open_file("/closure.o", &options);
  if (!object || libbpf_get_error(object))
   return 1;
  bpf_object__for_each_program(program, object)
   bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
  int error = bpf_object__load(object);
  FILE *log = fopen("/verifier.log", "w");
  if (log) { fputs(verifier_log, log); fclose(log); }
  printf("TRAP_LOAD result=%d errno=%d\n", error, errno);
  if (error)
   return 1;
  program = bpf_object__find_program_by_name(object, "terminal_trap_driver");
  if (!program)
   return 1;
  program_fd = bpf_program__fd(program);
  if (bpf_obj_get_info_by_fd(program_fd, &info, &size))
   return 1;
  printf("TRAP_ADMITTED jited_len=%u subprograms=%u btf_id=%u functions=%u\n",
   info.jited_prog_len, info.nr_jited_func_lens, info.btf_id, info.nr_func_info);
  struct terminal_trap_request input = { 0, 0 };
  LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in = &input, .ctx_size_in = sizeof(input));
  errno = 0;
  error = bpf_prog_test_run_opts(program_fd, &run);
  printf("TRAP_TEST_RUN error=%d errno=%d\n", error, errno);
  if (error != -EPERM || errno != EPERM)
   return 1;
  if (load_only) {
   bpf_object__close(object);
   puts("TRAP_LOAD_ONLY_DONE");
   return 0;
  }
 }
 device = open("/dev/terminal_trap_family", O_RDWR);
 if (device < 0) { perror("family device"); return 1; }
 for (unsigned function = 0; function < 2; function++)
  for (unsigned seed = 0; seed < 8; seed++) {
   struct terminal_trap_call call = { program_fd, { function, seed } };
   pid_t child = fork();
   if (child < 0)
    return 1;
   if (!child) {
    int result = ioctl(device, TERMINAL_TRAP_CALL, &call);
    _exit(function ? 120 : result == 42 + (int)(seed & 7) ? 0 : 121);
   }
   if (waitpid(child, &status, 0) != child)
    return 1;
   struct terminal_trap_record record = {};
   if (ioctl(device, TERMINAL_TRAP_RECORD, &record))
    return 1;
   printf("CASE %u %u %d %u %u %u %llu %llu %llu\n", function, seed,
    status, record.observed, record.trap, record.signal,
    (unsigned long long)record.error, (unsigned long long)record.ip,
    (unsigned long long)record.flags);
   if (record.pid != child || (function ?
       !WIFSIGNALED(status) || WTERMSIG(status) != SIGSEGV ||
       record.observed != 1 || record.trap != 6 || record.error != 0 :
       !WIFEXITED(status) || WEXITSTATUS(status) != 0 || record.observed))
    return 1;
  }
 close(device);
 if (object)
  bpf_object__close(object);
 puts("TRAP_DONE cases=16");
 return 0;
}
