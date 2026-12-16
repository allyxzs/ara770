.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara770 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara770 demo

grafico:
	./bin/ara770 grafico assets/grafico.svg

serve:
	./bin/ara770 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara770 grafico /tmp/ara770-grafico-check.svg
	diff assets/grafico.svg /tmp/ara770-grafico-check.svg
	./bin/ara770 demo > /dev/null
	./bin/ara770 reconciliar exemplo/gitops.json > /dev/null || test $$? -eq 2

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
