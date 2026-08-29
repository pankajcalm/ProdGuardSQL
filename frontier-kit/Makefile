.PHONY: setup test baseline advanced compare repro clean

PY ?= python3

setup:
	$(PY) -m pip install --break-system-packages -r requirements.lock

test:
	$(PY) -m pytest --basetemp=.pytest-tmp -p no:cacheprovider

baseline:
	$(PY) -m evals.runner --agent baseline --tasks evals/tasks.yaml

advanced:
	$(PY) -m evals.runner --agent advanced --tasks evals/tasks.yaml

compare:
	$(PY) -m evals.compare

# One command that regenerates every number in the write-up from scratch.
repro: setup test baseline advanced compare
	@echo ""
	@echo "Repro complete. Report: artifacts/results/comparison.md"

clean:
	rm -rf artifacts/results/*.json artifacts/results/*.md artifacts/trajectories/*.jsonl
