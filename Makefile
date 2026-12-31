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

.PHONY: study paper
study:
	$(PYTHON) -m pip install -r requirements-study.txt
	$(PYTHON) experiments/study.py

paper:
	$(PYTHON) experiments/summarize.py
	$(PYTHON) experiments/make_figures.py
	$(PYTHON) experiments/build_paper.py
	$(PYTHON) experiments/build_site.py
	$(PYTHON) experiments/build_deposit.py
