init:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

lab:
	. .venv/bin/activate && jupyter lab

test:
	. .venv/bin/activate && pytest -q
