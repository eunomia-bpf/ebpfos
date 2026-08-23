__attribute__((noinline)) unsigned int source_fixture(unsigned int value)
{
	if (!value)
		return 0;
	return 1 + source_fixture(value - 1);
}
