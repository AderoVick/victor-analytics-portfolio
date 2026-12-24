PYTHON ?= python
.PHONY: init report test lab

init:
	$(PYTHON) -m pip install -r requirements-dev.txt

report:
	$(PYTHON) -m src.pipeline

test:
	$(PYTHON) -m pytest -q

lab:
	$(PYTHON) -m jupyter lab
