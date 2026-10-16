// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdlib.h>
#include "delegated_view.h"
/* Exec discards the supervisor's inherited address space before this process
 * changes UID and becomes inspectable by the application workers. */
int main(int argc,char **argv)
{
 if(argc!=4)return 1;alarm(40);setvbuf(stdout,NULL,_IOLBF,0);
 int view=atoi(argv[1]),command=atoi(argv[2]),ack=atoi(argv[3]);
 if(pp_view_drop_credentials("courier",0))return 2;
 printf("delegated-courier-exec,%d,%d,1\n",getpid(),getppid());
 char token='r';if(write(ack,&token,1)!=1)return 3;
 if(read(command,&token,1)!=1||token!='c'||close(view))return 4;
 token='c';if(write(ack,&token,1)!=1)return 5;
 if(read(command,&token,1)!=1||token!='e')return 6;
 return 0;
}
