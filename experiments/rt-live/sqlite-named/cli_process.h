/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SQLITE_CLI_PROCESS_H
#define RT_SQLITE_CLI_PROCESS_H
#include <stdio.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/wait.h>
struct held_cli {pid_t pid;FILE *input,*output;};
static pid_t cli_start(int input,int output[2]){
 pid_t child=fork();if(child)return child;
 /* Either standard descriptor may be available to open/pipe2. Preserve both
  * sources before overwriting either destination, then let dup2 clear CLOEXEC
  * on the final descriptors. Closing an original fd 0/1 would close the new
  * stream; dup2(fd,fd) would instead retain its old CLOEXEC flag. */
 int saved_input=fcntl(input,F_DUPFD_CLOEXEC,3);
 int saved_output=fcntl(output[1],F_DUPFD_CLOEXEC,3);
 if(saved_input<0||saved_output<0||dup2(saved_input,0)<0||dup2(saved_output,1)<0)_exit(126);
 close(saved_input);close(saved_output);
 if(input>1)close(input);
 if(output[0]>1)close(output[0]);
 if(output[1]>1)close(output[1]);
 execl("/ld.so","/ld.so","--library-path","/","/sqlite3","-batch",NULL);_exit(127);
}
static int cli_hold(struct held_cli *client){
 int input[2],output[2];if(pipe2(input,O_CLOEXEC)||pipe2(output,O_CLOEXEC))return 1;
 client->pid=cli_start(input[0],output);if(client->pid<0)return 1;
 close(input[0]);close(output[1]);
 client->input=fdopen(input[1],"w");client->output=fdopen(output[0],"r");
 return !client->input||!client->output;
}
static int cli_end(struct held_cli *client){
 int errors=fclose(client->input)!=0,status=0;char byte;
 errors+=fread(&byte,1,1,client->output)!=0||ferror(client->output);errors+=fclose(client->output)!=0;
 errors+=waitpid(client->pid,&status,0)!=client->pid||status!=0;return errors;
}
#endif
