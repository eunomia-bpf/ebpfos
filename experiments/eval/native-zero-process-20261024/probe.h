// Actual read(2) through /dev/zero into a guarded private user buffer.
#ifndef WK_ZERO_PROBE_H
#define WK_ZERO_PROBE_H
#include <sys/mman.h>
#include <sys/resource.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <vector>
static uint64_t stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))throw std::runtime_error("monotonic clock");return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
struct ZeroGuard {
 char *memory;size_t page;int fd;
 ZeroGuard(){page=sysconf(_SC_PAGESIZE);memory=(char*)mmap(nullptr,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(memory==MAP_FAILED||mprotect(memory+page,page,PROT_NONE))throw std::runtime_error("guard mapping");fd=open("/dev/zero",O_RDONLY|O_CLOEXEC);if(fd<0)throw std::runtime_error("open zero");}
 ~ZeroGuard(){close(fd);munmap(memory,2*page);}
 struct Result {long result;unsigned zeroed;uint64_t wall;};
 Result read(unsigned valid){if(!valid||valid>=page)throw std::runtime_error("invalid guard length");char *start=memory+page-valid;memset(start,0xa5,valid);errno=0;auto t=stamp();ssize_t n=::read(fd,start,valid+1);auto wall=stamp()-t;long answer=n<0?-errno:n;unsigned zeroed=0;for(unsigned i=0;i<valid;++i)zeroed+=start[i]==0;return{answer,zeroed,wall};}
};
static std::vector<unsigned> corpus(unsigned count,uint64_t seed,const std::vector<unsigned>&exclude={}){
 std::vector<unsigned> values;while(values.size()<count){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;unsigned n=1+seed%4095;bool used=false;for(auto x:exclude)used|=x==n;for(auto x:values)used|=x==n;if(!used)values.push_back(n);}return values;
}
#endif
