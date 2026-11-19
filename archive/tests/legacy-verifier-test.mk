# Retired from verifier/Makefile on 2026-11-19; pytest owns test execution.
test: all
	python3 test_offline.py --binary $(BUILD)/offline --out $(BUILD)/tests
