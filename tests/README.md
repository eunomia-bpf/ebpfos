# Shared test fixtures

Compiler integration cases live in [compiler/](compiler/); the other directories hold source fixtures for existing kernel-function behaviors. Runtime controls live beside their implementation in [runtime/tests/](../runtime/tests/).

[Testing](../docs/testing.md), the root Makefile and pytest configuration describe the existing entry points. Standalone checks in [verifier/](../verifier/README.md) have their own integration boundary.

`make test` is the shared entry. `pytest.ini` names all live test roots and
excludes `archive/`. [compiler/conftest.py](compiler/conftest.py) adapts the
retained LLVM RUN/FileCheck format into pytest items without changing those
regressions. The retired separate Make targets remain in
[archive/tests/legacy-test-targets.mk](../archive/tests/legacy-test-targets.mk).
