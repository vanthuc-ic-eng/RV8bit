SHELL := /bin/bash
.DEFAULT_GOAL := help
JOBS ?= 2
export JOBS
export PYTHONDONTWRITEBYTECODE := 1

.PHONY: help test fe ppa wave coverage lec verify-fe release verify-pd-input clean setup-fe doctor check audit
WRITERS := test fe ppa wave coverage lec verify-fe release clean
ifneq ($(words $(filter $(WRITERS),$(MAKECMDGOALS))),0)
ifneq ($(words $(filter $(WRITERS),$(MAKECMDGOALS))),1)
$(error Run only one build-writing target per make invocation)
endif
endif
help:
	@echo "make test     Clean build, test current RTL and SAT"
	@echo "make fe       Clean build, synth + STA (FE12)"
	@echo "make ppa      Clean build, RTL DV + FE12 + mapped power"
	@echo "make wave     Clean build, smoke waveform"
	@echo "make clean    Remove build outputs; refuses to delete backend data pending review"
	@echo "make setup-fe Install pinned tool image and PDK in external cache"
	@echo "make doctor   Check tool/PDK environment"
	@echo "make coverage   Clean instrumented 40-case DV; build/coverage/summary.rpt"
	@echo "make lec        Clean FE12 then equivalence attempt; build/lec/summary.rpt"
	@echo "make verify-fe  Clean once, DV + FE12 + power + coverage + LEC + acceptance"
	@echo "make release VERSION=fe-v1.0.0  Full FE acceptance, then immutable release if PASS"
	@echo "make verify-pd-input FE_RELEASE=/absolute/path  Verify accepted release package"
	@echo "Run targets clean build once; verify-pd-input, doctor, check and audit are read-only."
test fe ppa wave coverage lec verify-fe clean:
	python3 scripts/run.py $@
release:
	python3 scripts/run.py release $(VERSION)
verify-pd-input:
	python3 scripts/pd.py verify
setup-fe:
	bash tools/setup_fe.sh
doctor:
	python3 scripts/fe.py doctor
check audit:
	python3 scripts/fe.py check
