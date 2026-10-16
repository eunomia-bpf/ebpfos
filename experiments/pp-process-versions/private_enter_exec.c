// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "abi.h"
#include "../rt-live/function_view_process.h"
int main(int argc,char **argv)
{
 if(argc!=10)return 2;setvbuf(stdout,NULL,_IOLBF,0);errno=0;
 int result=rt_function_view_enter_private(PP_PROCESS_VIEW_FD,PP_PROCESS_VIEW_FD),error=errno;
 printf("private-after-exec,%d,%d,%d,%d\n",atoi(argv[3]),getpid(),result,error);
 if(result!=PP_PROCESS_VIEW_FD)return 3;
 execv("/private-policy-worker",argv);return 127;
}
