#include <grp.h>
#include <unistd.h>
int main(int argc,char **argv){
  (void)argc;gid_t ids[4097];for(int i=0;i<4097;i++)ids[i]=i;
  if(setgroups(4097,ids))return 101;
  argv[0]="/function-measure-real";execv(argv[0],argv);return 102;
}
