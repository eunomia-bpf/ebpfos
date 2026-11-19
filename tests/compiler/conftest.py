"""Collect the retained LLVM regression format through pytest."""
from functools import cache
from pathlib import Path

import pytest


HERE = Path(__file__).resolve().parent


@cache
def compiler_suite(configuration=None):
    # Configuration and RUN/FileCheck semantics remain the existing LLVM
    # format. Configure lazily: collection itself builds no compiler tools.
    from lit.LitConfig import LitConfig
    from lit.Test import TestSuite
    from lit.TestingConfig import TestingConfig
    runner = LitConfig('pytest compiler regressions', [], 'note', False, False, [],
                       False, False, False, 'smart',
                       {'compiler-config': str(configuration)} if configuration else {})
    config = TestingConfig.fromdefaults(runner)
    config.load_from_path(str(HERE/'lit.cfg.py'), runner)
    suite = TestSuite(config.name, config.test_source_root, config.test_exec_root, config, runner)
    return runner, suite


class CompilerCase(pytest.Item):
    def runtest(self):
        from lit.Test import Test, UNSUPPORTED
        runner, suite = compiler_suite(self.config.getoption('--compiler-config'))
        case = Test(suite, self.path.relative_to(HERE).parts, suite.config)
        result = suite.config.test_format.execute(case, runner)
        if result.code == UNSUPPORTED:
            pytest.skip(result.output)
        if result.code.isFailure:
            pytest.fail(result.output, pytrace=False)

    def reportinfo(self):
        return self.path, 0, self.name


class CompilerFile(pytest.File):
    def collect(self):
        yield CompilerCase.from_parent(self, name=self.path.name)


def pytest_collect_file(file_path, parent):
    if file_path.suffix in {'.ll', '.test'}:
        return CompilerFile.from_parent(parent, path=file_path)
