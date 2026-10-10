/* Preserve the kernel's per-CPU section in the host metadata fixture. */
SECTIONS { .data..percpu : { *(.data..percpu) } } INSERT BEFORE .data;
