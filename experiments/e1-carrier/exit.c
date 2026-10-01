// SPDX-License-Identifier: GPL-2.0
#include <stdio.h>
#include <sys/io.h>
int main(void)
{
    if (ioperm(0xf4, 1, 1)) { perror("ioperm"); return 1; }
    outb(0, 0xf4);
    return 0;
}
