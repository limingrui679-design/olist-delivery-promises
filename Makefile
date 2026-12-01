PYTHON ?= python
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
.PHONY: verify reproduce analyze
verify:
	$(PYTHON) -m unittest discover -s tests
	$(PYTHON) -m tools.verify
reproduce:
	$(PYTHON) -m tools.verify --reproduce
analyze:
	$(PYTHON) -m tools.study
