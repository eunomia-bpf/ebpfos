/* Current-source callee semantics, independently checked after the cut. */
extern int consumer(int value);

int main(void)
{
	return consumer(5) != 25;
}
