.PHONY: check test smoke doc package install clean bootstrap-issues publish-bootstrap

check:
	./scripts/check

test:
	l3build check

smoke:
	./scripts/smoke-tex

doc:
	l3build doc

package:
	l3build ctan
	mv -f paperlessngx-ctan.zip build/

install:
	l3build install

clean:
	l3build clean
	rm -rf build

bootstrap-issues:
	./scripts/bootstrap-issues

publish-bootstrap:
	./scripts/publish-bootstrap
