.PHONY: check test smoke e2e demo doc package install clean bootstrap-issues publish-bootstrap

check:
	./scripts/check

test:
	l3build check

smoke:
	./scripts/smoke-tex

e2e:
	python3 testfiles/e2e/test_real_paperless.py

demo:
	./scripts/demo

doc:
	./scripts/run-l3build doc

package:
	./scripts/run-l3build ctan

install:
	l3build install

clean:
	l3build clean
	rm -rf build

bootstrap-issues:
	./scripts/bootstrap-issues

publish-bootstrap:
	./scripts/publish-bootstrap
