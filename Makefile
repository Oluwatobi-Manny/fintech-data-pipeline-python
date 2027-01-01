
.PHONY: test test-integration lint run

test:
	pytest -v -m "not integration"

test-integration:
	pytest -v -m integration

lint:
	ruff check .

run:
	fintech-pipeline $(ARGS)