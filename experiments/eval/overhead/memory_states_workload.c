// SPDX-License-Identifier: GPL-2.0-only
// Name only the measurement worker; all kernel calls remain normal system calls.
#include <sys/prctl.h>
#define main ev_mapping_main
#include "../usefulness/memory_mappings.c"
#undef main
int main(int argc,char **argv) {
 if(prctl(PR_SET_NAME,"ev-memory",0,0,0))return 14;
 return ev_mapping_main(argc,argv);
}
