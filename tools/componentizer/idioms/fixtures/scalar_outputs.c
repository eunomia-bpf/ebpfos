// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
static unsigned int narrow;
static word wide, update, conditional;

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

__attribute__((noinline)) word v_scalar_conditional(volatile word *p, word n, word value)
{
    if (!(n & 1))
        return 0;
    *p=value;
    return 1;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    narrow=input[3];wide=input[4];update=input[1];conditional=input[2];
    v_scalar_outputs(&narrow,&wide,input[1],input[2]);
    word old=v_scalar_update(&update,input[0]);
    word written=v_scalar_conditional(&conditional,input[0],input[1]);
    input[0]=written;input[1]=update;input[2]=old;
    input[3]=narrow;input[4]=wide;input[5]=conditional;
    return 0;
}
