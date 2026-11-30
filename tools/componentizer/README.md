# Compiler

Run `python3 tools/compiler.py AREA COMMAND [ARGUMENTS]`. Use `--help` at the
root or area to list commands, and after a command to read its options.

Each area declares its public operations in `commands.json`. Python modules
provide `main(argv=None)` as well as their existing library functions. Shell
build recipes provide a sourced `compiler_command` function; the driver keeps
the original shell, working directory, arguments and `$0`. Compiler passes
and their internal executable tools keep their existing interfaces.

Examples:

```sh
python3 tools/compiler.py whole-kernel build /var/tmp/function-split
python3 tools/compiler.py whole-kernel split --executable /var/tmp/function-split -- \
  --input linked-ir.bc --out /var/tmp/function-units
```

Python callers can import library functions directly, or use
`componentizer.driver.command(area, operation, *arguments)` to construct a
subprocess invocation. Tests remain directly runnable. Build and run commands
are documented in the [repository guide](../../README.md).
