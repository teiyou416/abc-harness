# One target per command in AGENTS.md. Each target is the command you would
# otherwise type.

.PHONY: check lint fmt test test-docker test-modal test-live tune eval-judge image example example-blocksim

check: lint test          ## run before every commit

lint:                     ## lint src/ and tests/
	uv run ruff check src tests

fmt:                      ## format and auto-fix
	uv run ruff format src tests
	uv run ruff check --fix src tests

test:                     ## offline tests: no Docker, no API key
	uv run pytest -m "not docker and not live and not judge_eval and not modal"

test-docker:              ## tests that need a Docker daemon
	uv run pytest -m docker

test-modal:               ## tests in real Modal Sandboxes (a Modal token in .env; a few cents)
	uv run pytest -m modal

test-live:                ## tests that call a real model or API
	uv run pytest -m live

tune:                     ## unattended tuning run over examples/tuning/testset_1.toml (test set 1); NOTE="<change under test>"
	uv run abc-harness tune --note "$(NOTE)"

eval-judge:               ## judge the gold cases and compare with their labels; MODEL=<name> picks the judge
	JUDGE_EVAL_MODEL=$(MODEL) uv run pytest -m judge_eval -s

image:                    ## build every image: simulators, PDF parser, plot
	uv run abc-harness image build

example:                  ## review and run the M1 example plan
	uv run abc-harness run examples/simblock-baseline.toml

example-blocksim:         ## review and run the BlockSim example plan
	uv run abc-harness run examples/blocksim-baseline.toml
