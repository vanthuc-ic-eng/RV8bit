SHELL := /bin/bash
.DEFAULT_GOAL := help
JOBS ?= 2
export JOBS
export PYTHONDONTWRITEBYTECODE := 1

.PHONY: help test fe ppa wave clean setup-fe doctor check audit
help:
	@echo "make test     Clean build, test current RTL and SAT"
	@echo "make fe       Clean build, synth + STA (FE12)"
	@echo "make ppa      Clean build, RTL DV + FE12 + mapped power"
	@echo "make wave     Clean build, smoke waveform"
	@echo "make clean    Remove all build outputs (PDK stays in external cache)"
	@echo "make setup-fe Install pinned tool image and PDK in external cache"
	@echo "make doctor   Check tool/PDK environment"
test fe ppa wave clean:
	python3 scripts/run.py $@
setup-fe:
	bash tools/setup_fe.sh
doctor:
	python3 scripts/fe.py doctor
check audit:
	python3 scripts/fe.py check
