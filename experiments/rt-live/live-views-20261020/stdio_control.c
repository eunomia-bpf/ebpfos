// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdio.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#ifndef CLI_PROCESS_HEADER
#define CLI_PROCESS_HEADER "../sqlite-named/cli_process.h"
#endif
#include CLI_PROCESS_HEADER
int main(void)
{
 unsigned failures=0;puts("closed_standard_descriptors,errors");fflush(stdout);
 for(unsigned mask=0;mask<4;++mask){
  pid_t sandbox=fork();if(sandbox<0)return 10;
  if(!sandbox){
   signal(SIGPIPE,SIG_IGN);if(mask&1)close(0);if(mask&2)close(1);
   struct held_cli client={};if(cli_hold(&client))_exit(11);
   int errors=fputs(".bail on\nSELECT 37+1;\n",client.input)<0||fflush(client.input)!=0;
   char line[32];if(!fgets(line,sizeof(line),client.output)||strcmp(line,"38\n"))errors++;
   errors+=cli_end(&client);_exit(errors?1:0);
  }
  int status=0;if(waitpid(sandbox,&status,0)!=sandbox)return 12;
  unsigned errors=!WIFEXITED(status)||WEXITSTATUS(status)!=0;printf("%u,%u\n",mask,errors);fflush(stdout);failures+=errors;
 }
 return failures?1:0;
}
