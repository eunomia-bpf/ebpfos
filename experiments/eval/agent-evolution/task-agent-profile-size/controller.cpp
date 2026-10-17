// SPDX-License-Identifier: GPL-2.0-only
#define WK_PREFLIGHT_CONTROLLER_LIBRARY
#include "../task-agent-preflight/controller.cpp"
#undef WK_PREFLIGHT_CONTROLLER_LIBRARY
int main(int argc,char**argv){
 if(argc!=4)return 2;
 unsigned n=0;if(!strcmp(argv[1],"full"))n=4096;else if(!strcmp(argv[1],"short"))n=64;else return 2;
 bool reverse=!strcmp(argv[2],"reverse");if(!reverse&&strcmp(argv[2],"forward"))return 2;
 bool observed=!strcmp(argv[3],"observed"),shift=!strcmp(argv[3],"shift");
 if(!observed&&!shift&&strcmp(argv[3],"aligned"))return 2;
 return preflight(false,reverse,observed,false,n,shift?'L':'N');
}
