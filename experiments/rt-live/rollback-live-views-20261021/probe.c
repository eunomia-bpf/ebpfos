// SPDX-License-Identifier: GPL-2.0-only
#include <string.h>
#define main rt_mapping_probe
#include "../complete-process-views-20261021/probe.c"
#undef main
int main(int argc,char **argv){int result=rt_mapping_probe();return result?result:argc==2&&!strcmp(argv[1],"--fail")?7:0;}
