// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
static unsigned int narrow;
static word wide, update;

__attribute__((noinline)) void v_scalar_outputs(unsigned int *small, word *large, word a, word b)
{
    *small=(unsigned int)(a*b+(a>>32));
    *large=(a^b) + (a<<17) - (b>>11);
}

__attribute__((noinline)) word v_scalar_update(volatile word *p, word n)
{
    word old=*p;
    *p=old+n;
    return old;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    narrow=input[3];wide=input[4];update=input[1];
    v_scalar_outputs(&narrow,&wide,input[1],input[2]);
    input[2]=v_scalar_update(&update,input[0]);
    input[3]=narrow;input[4]=wide;input[5]=update;
    return 0;
}
