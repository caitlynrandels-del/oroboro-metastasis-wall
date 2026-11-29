# Thin wrappers around ./oro
# Examples:
#   make doctor
#   make run SRC=/path/to/oroboro-relay
#   make vision SRC=/path/to/VisionRxGuesstimate
#   make vision SRC=/path/to/VisionRxGuesstimate DRY_RUN=1

ORO := $(dir $(lastword $(MAKEFILE_LIST)))oro
FLAGS :=
ifneq ($(DRY_RUN),)
FLAGS += --dry-run
endif
ifneq ($(PORT),)
FLAGS += --port $(PORT)
endif

.PHONY: help doctor run serve vision python deploy

help:
	@echo "make doctor"
	@echo "make run SRC=path"
	@echo "make serve SRC=path"
	@echo "make vision SRC=path          # Vision Pro simulator on a Mac"
	@echo "make vision SRC=path DRY_RUN=1"
	@echo "make python SRC=path"
	@echo "make deploy SRC=path          # enable GitHub Pages (explicit only)"
	@$(ORO) --version

doctor:
	$(ORO) doctor

run:
	@test -n "$(SRC)" || (echo "usage: make run SRC=path" >&2; exit 1)
	$(ORO) run $(FLAGS) "$(SRC)"

serve:
	@test -n "$(SRC)" || (echo "usage: make serve SRC=path" >&2; exit 1)
	$(ORO) serve $(FLAGS) "$(SRC)"

vision:
	@test -n "$(SRC)" || (echo "usage: make vision SRC=path" >&2; exit 1)
	$(ORO) vision $(FLAGS) "$(SRC)"

python:
	@test -n "$(SRC)" || (echo "usage: make python SRC=path" >&2; exit 1)
	$(ORO) python $(FLAGS) "$(SRC)"

deploy:
	@test -n "$(SRC)" || (echo "usage: make deploy SRC=path" >&2; exit 1)
	$(ORO) deploy $(FLAGS) "$(SRC)"
