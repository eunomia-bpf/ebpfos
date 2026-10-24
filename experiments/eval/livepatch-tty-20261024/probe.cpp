// Keep the recorded TTY workload; give each native worker its own process group.
#define main wk_tty_probe_main
#include "../stable-tty-process-20261024/probe.cpp"
#undef main
int main(int argc,char **argv) {
    if(setpgid(0,0))return 2;
    return wk_tty_probe_main(argc,argv);
}
