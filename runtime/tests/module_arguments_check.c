// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdarg.h>
static FILE *checks;
static char log_buffer[1<<20];
static int report(enum libbpf_print_level level,const char *format,va_list arguments)
{(void)level;return vfprintf(stderr,format,arguments);}
static void check(const char *name,long actual,long expected)
{fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(checks);if(actual!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d\n",name,actual,expected,errno);exit(1);}}
static struct bpf_object *open_object(const char *path)
{
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log_buffer,.kernel_log_size=sizeof(log_buffer),.kernel_log_level=1);
 memset(log_buffer,0,sizeof(log_buffer));struct bpf_object *object=bpf_object__open_file(path,&options);
 check("object_open",libbpf_get_error(object),0);
 struct bpf_program *program;
 bpf_object__for_each_program(program,object){bpf_program__set_log_buf(program,log_buffer,sizeof(log_buffer));bpf_program__set_log_level(program,2);}
 return object;
}
static void save_log(const char *path)
{FILE *f=fopen(path,"w");check("log_open",f!=NULL,1);fputs(log_buffer,f);fclose(f);}
static int unload(void){return syscall(SYS_delete_module,"pointer_core_fixture",O_NONBLOCK);}
int main(void)
{
 libbpf_set_print(report);
 checks=fopen("/output/module-checks.csv","w");if(!checks)return 2;fprintf(checks,"check,expected,actual,passed\n");
 struct bpf_object *bad=open_object("/module-wrong.o");int error=bpf_object__load(bad);save_log("/output/rejected.log");
 check("different_module_type_refused",error,-EACCES);check("matching_type_diagnostic",strstr(log_buffer,"pc_cookie is expected")!=NULL,1);bpf_object__close(bad);
 check("failed_load_releases_module",unload(),0);
 int fd=open("/fixture.ko",O_RDONLY);check("module_open",fd>=0,1);check("module_reload",syscall(SYS_finit_module,fd,"",0),0);close(fd);
 struct bpf_object *good=open_object("/module-arguments.o");check("module_arguments_load",bpf_object__load(good),0);save_log("/output/accepted.log");
 long result=unload();int busy=errno;check("program_holds_type_module",result,-1);check("module_busy",busy==EBUSY||busy==EWOULDBLOCK,1);
 struct bpf_program *program=bpf_object__find_program_by_name(good,"module_arguments");check("syscall_program",program!=NULL,1);
 LIBBPF_OPTS(bpf_test_run_opts,run);
 check("syscall_run",bpf_prog_test_run_opts(bpf_program__fd(program),&run),0);check("probe_read_result",run.retval,64);
 bpf_object__close(good);
 /* Program destruction runs after the normal RCU retirement work. */
 for(unsigned i=0;i<1000;i++){
  result=unload();if(!result||!(errno==EBUSY||errno==EWOULDBLOCK))break;usleep(10000);
 }
 check("program_close_releases_module",result,0);fclose(checks);return 0;
}
