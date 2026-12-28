.PHONY: all fmt vet lint lint-tool lint-fix test test-race build clean tidy ci security deps-check help hooks init podman-build podman-push podman podman-clean

BINARY := reference
BIN_DIR := bin

VERSION ?= $(shell git describe --tags --always --dirty 2>/dev/null || echo "dev")
COMMIT  := $(shell git rev-parse --short HEAD 2>/dev/null || echo "unknown")
LDFLAGS := -ldflags "-X main.version=$(VERSION) -X main.commit=$(COMMIT)"

# golangci-lint is a prerequisite at this version (AGENTS.md, Toolchain)
GOLANGCI_LINT_VERSION ?= v2.16.0
# The binary under the Go path when one exists, the one on the PATH otherwise.
GOLANGCI_LINT_HOME := $(shell go env GOPATH)/bin/golangci-lint
GOLANGCI_LINT := $(or $(wildcard $(GOLANGCI_LINT_HOME)),$(shell command -v golangci-lint 2>/dev/null),$(GOLANGCI_LINT_HOME))

# Container settings
IMAGE ?= reference
TAG ?= latest

all: fmt vet test build

fmt:
	go fmt ./...

fmt-check:
	@unformatted=$$(gofmt -l .); test -z "$$unformatted" || { echo "unformatted: $$unformatted"; exit 1; }

vet:
	go vet ./...

# One fix for both cases: upstream's install page, with the place and version to use.
define GOLANGCI_LINT_FIX
echo "  Install $(GOLANGCI_LINT_VERSION) into $(dir $(GOLANGCI_LINT)) (binary install):" >&2; \
echo "  https://golangci-lint.run/docs/welcome/install/local/" >&2
endef

lint-tool:
	@test -x $(GOLANGCI_LINT) || { \
		echo "golangci-lint $(GOLANGCI_LINT_VERSION) is required and $(GOLANGCI_LINT) does not exist." >&2; \
		$(GOLANGCI_LINT_FIX); exit 1; }
	@found=$$($(GOLANGCI_LINT) version --short 2>/dev/null); test "v$$found" = "$(GOLANGCI_LINT_VERSION)" || { \
		echo "golangci-lint $(GOLANGCI_LINT_VERSION) is required and $(GOLANGCI_LINT) reports '$$found'." >&2; \
		$(GOLANGCI_LINT_FIX); exit 1; }

lint: lint-tool
	$(GOLANGCI_LINT) run

lint-fix: lint-tool
	$(GOLANGCI_LINT) run --fix

test:
	go test -v ./...

test-race:
	CGO_ENABLED=1 go test -race -v ./...

# The vendored harness runtime under scripts/ carries its own test suites,
# but they are NOT wired into ci: the runtime is an immutable released
# artifact between materializations, verified once at materialize time.
# The project build verifies project code only.

test-coverage:
	go test -coverprofile=coverage.out -covermode=atomic ./...
	go tool cover -func=coverage.out

build:
	@mkdir -p $(BIN_DIR)
	go build $(LDFLAGS) -o $(BIN_DIR)/$(BINARY) .

clean:
	rm -rf $(BIN_DIR) coverage.out
	go clean

tidy:
	go mod tidy

tidy-check:
	go mod tidy -diff

ci: tidy-check fmt-check vet lint deps-check test build

# The checksum check needs no network, so it runs first: a scan that cannot
# start must not leave it unrun.
security:
	go mod verify
	go run golang.org/x/vuln/cmd/govulncheck@latest ./...

# Prohibited modules from docs/system-design.md#dependency-policy
PROHIBITED_MODULES := github.com/stretchr/testify github.com/onsi/gomega \
	go.uber.org/zap github.com/sirupsen/logrus \
	github.com/gin-gonic/gin github.com/go-chi/chi github.com/gorilla/mux \
	github.com/google/wire go.uber.org/dig \
	github.com/golang/mock github.com/vektra/mockery \
	github.com/prometheus/client_golang github.com/prometheus/common \
	k8s.io/client-go k8s.io/api k8s.io/apimachinery sigs.k8s.io/controller-runtime

deps-check:
	@VIOLATIONS=""; \
	DEPS=$$(go list -m all 2>/dev/null | awk '{print $$1}'); \
	for mod in $(PROHIBITED_MODULES); do \
		if echo "$$DEPS" | grep -q "^$$mod$$"; then \
			VIOLATIONS="$$VIOLATIONS  - $$mod\n"; \
		fi; \
	done; \
	if [ -n "$$VIOLATIONS" ]; then \
		echo "ERROR: prohibited dependencies found:"; \
		printf "$$VIOLATIONS"; \
		echo "See docs/system-design.md#dependency-policy"; \
		exit 1; \
	fi; \
	echo "deps-check: all dependencies comply with policy"

# Project setup
init:
	@if [ -z "$(PROJECT)" ]; then read -p "Project name (binary): " PROJECT; fi; \
	if [ -z "$(DESCRIPTION)" ]; then read -p "Description (one sentence): " DESCRIPTION; fi; \
	if [ -z "$(MODULE)" ]; then read -p "Go module path: " MODULE; fi; \
	find . -type f \( -name '*.md' -o -name '*.go' -o -name 'Makefile' -o -name 'go.mod' \) \
		-not -path './.git/*' -not -path './.claude/templates/*' -exec sed -i "s|{{PROJECT_NAME}}|$$PROJECT|g" {} +; \
	find . -type f -name '*.md' -not -path './.git/*' -not -path './.claude/templates/*' -exec sed -i "s|{{PROJECT_DESCRIPTION}}|$$DESCRIPTION|g" {} +; \
	find . -type f \( -name '*.go' -o -name 'go.mod' \) -not -path './.git/*' -exec sed -i "s|{{MODULE_PATH}}|$$MODULE|g" {} +; \
	go mod tidy
	@echo "Done. Run 'make hooks' to install git hooks."

hooks:
	git config core.hooksPath .githooks
	@echo "Git hooks installed from .githooks/"

# Container targets
podman-build:
	podman build -t $(IMAGE):$(TAG) -f deploy/Dockerfile .

podman-push:
	podman push $(IMAGE):$(TAG)

podman: podman-build podman-push

podman-clean:
	podman rmi $(IMAGE):$(TAG) 2>/dev/null || true

help:
	@echo "Setup:   init hooks"
	@echo "Build:   all fmt vet lint lint-tool lint-fix test test-race test-coverage build clean tidy ci security deps-check"
	@echo "Podman:  podman-build podman-push podman podman-clean"
	@echo ""
	@echo "Note: test-race requires CGO_ENABLED=1 and a C compiler (gcc)"
