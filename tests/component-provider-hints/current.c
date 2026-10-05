/* Host-only splitter diagnostic; this is not a kernel replacement. */
__attribute__((noinline)) int hinted(int value)
{
	return value + 17;
}

int consumer(int value)
{
	return hinted(value) + 3;
}
