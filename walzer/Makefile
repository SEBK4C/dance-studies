PYTHON ?= .venv/bin/python
export OPENBLAS_NUM_THREADS = 1
export CXX
.NOTPARALLEL:
.PHONY: test audit study rehearsal music films verify guide

study: audit
	$(PYTHON) viewer.py
	$(PYTHON) booklets.py

routes.so: routes.cpp
	$(CXX) -O3 -std=c++17 -fPIC -shared $< -o $@

build:
	mkdir -p build

test: routes.so | build
	$(PYTHON) -m unittest -v test_score
	$(PYTHON) scan.py check

audit: routes.so | build
	$(PYTHON) checkfilm.py

rehearsal: routes.so | build
	$(PYTHON) film.py

build/faust.mp3: | build
	$(PYTHON) -c 'from soundtrack import fetch; fetch()'

music: routes.so build/faust.mp3
	$(PYTHON) film.py --music

films: rehearsal music

verify:
	$(PYTHON) verify.py

build/Walzer-Bela.html: build/faust.mp3 study
	$(PYTHON) viewer.py --audio

guide: build/Walzer-Bela.html
	node guide/check.cjs
	cp guide/index.html build/demo/
	cp node_modules/gsap/dist/gsap.min.js build/demo/assets/
	cp /usr/share/fonts/noto/NotoSansMono-Regular.ttf /usr/share/fonts/noto/NotoSerif-Medium.ttf /usr/share/fonts/noto/NotoSans-Regular.ttf build/demo/assets/
	$(PYTHON) -c "from soundtrack import pulse; pulse('build/demo/assets/pulse.wav',16)"
	cd build/demo && hyperframes lint && hyperframes check && hyperframes render --quality high --workers 1 --output ../walzer-guide.mp4
