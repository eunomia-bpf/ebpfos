// Measure the upstream livepatch load/disable calls and actual transition completion.
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>
#include <string>
static uint64_t now() { timespec t{}; if(clock_gettime(CLOCK_MONOTONIC,&t))std::exit(2);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static int state(const std::string &path) {
    int fd=open(path.c_str(),O_RDONLY|O_CLOEXEC);char value=0;
    if(fd<0)return -errno;
    int result=read(fd,&value,1)==1?value-'0':-EIO;close(fd);return result;
}
int main(int argc,char **argv) {
    if(argc>=5&&!std::strcmp(argv[1],"job")) {
        auto begin=now();pid_t child=fork();
        if(child==0){execvp(argv[3],argv+3);_exit(127);}
        if(child<0)return 2;
        rusage usage{};int status=0;if(wait4(child,&status,0,&usage)!=child)return 2;
        auto end=now();FILE *file=std::fopen(argv[2],"w");if(!file)return 2;
        auto cpu=(uint64_t(usage.ru_utime.tv_sec)+usage.ru_stime.tv_sec)*1000000000
                +(uint64_t(usage.ru_utime.tv_usec)+usage.ru_stime.tv_usec)*1000;
        std::fprintf(file,"child_pid,wall_ns,cpu_ns,wait_status\n%d,%llu,%llu,%d\n",child,
            (unsigned long long)(end-begin),(unsigned long long)cpu,status);
        if(std::fclose(file))return 2;
        return WIFEXITED(status)?WEXITSTATUS(status):1;
    }
    if(argc!=4)return 2;
    if(!std::strcmp(argv[1],"unload")) {
        auto begin=now();int result=syscall(SYS_delete_module,argv[3],O_NONBLOCK);int error=result<0?errno:0;
        auto end=now();std::printf("operation,patch,syscall_ns,errno\nunload,%s,%llu,%d\n",argv[3],(unsigned long long)(end-begin),error);
        return error?1:0;
    }
    bool install=!std::strcmp(argv[1],"install");
    std::string base="/sys/kernel/livepatch/"+std::string(argv[3]);
    int fd=open(install?argv[2]:(base+"/enabled").c_str(),(install?O_RDONLY:O_WRONLY)|O_CLOEXEC);
    if(fd<0){std::fprintf(stderr,"control open: %s\n",std::strerror(errno));return 2;}
    auto begin=now();int result=install?syscall(SYS_finit_module,fd,"",0):int(write(fd,"0",1)!=1?-1:0);
    int error=result<0?errno:0;auto syscall_end=now();close(fd);
    int transition=-1,enabled=-1;unsigned reads=0;
    if(!error)do {
        transition=state(base+"/transition");enabled=state(base+"/enabled");++reads;
        if(transition<=0)break;
        usleep(1000);
    }while(now()-begin<10000000000ULL);
    auto end=now();
    // This upstream kernel removes a disabled patch's sysfs object after
    // unpatching completes. Preserve those ENOENT reads as retirement.
    bool retired=!install&&enabled==-ENOENT&&transition==-ENOENT;
    bool complete=!error&&(retired||(!transition&&enabled==int(install)));
    std::printf("operation,patch,syscall_ns,completion_ns,post_syscall_ns,transition_reads,errno,enabled,transition,scope,completion\n%s,%s,%llu,%llu,%llu,%u,%d,%d,%d,global,%s\n",argv[1],argv[3],
        (unsigned long long)(syscall_end-begin),(unsigned long long)(end-begin),(unsigned long long)(end-syscall_end),reads,error,enabled,transition,
        complete?(retired?"retired":"enabled"):"incomplete");
    return complete?0:1;
}
