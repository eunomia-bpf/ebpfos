// SPDX-License-Identifier: GPL-2.0-only
// Diagnose the configured native timer API before any selected component.
#include <sys/time.h>
#include <cerrno>
#include <cstdio>
int main(){
 itimerval timer{};timer.it_value.tv_usec=10000;errno=0;
 int result=setitimer(ITIMER_REAL,&timer,nullptr),error=errno;
 std::printf("result,error,expected_error,pass\n%d,%d,%d,%d\n",result,error,ENOSYS,result==-1&&error==ENOSYS);
 return result==-1&&error==ENOSYS?0:1;
}
