
.PHONY: test lint run

test:
	pytest -v

lint:
	ruff check .

run:
	fintech-pipeline $(ARGS)