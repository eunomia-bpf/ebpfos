// SPDX-License-Identifier: GPL-2.0-only
#define RT_SURVIVING_MAIN retained_surviving_main
#include "../surviving-exec-views-20261021/reader.c"
#undef RT_SURVIVING_MAIN
int __wrap_main(int argc,char**argv)
{if(setenv("RT_FIXTURE_LIVE_LEADER","1",1))return 1;return retained_surviving_main(argc,argv);}
