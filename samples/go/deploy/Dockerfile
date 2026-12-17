# Build stage
FROM golang:1.27 AS builder

WORKDIR /src
# go.mod, and go.sum once the module has a dependency
COPY go.* ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -ldflags "-s -w" -o /bin/app .

# Runtime stage
FROM gcr.io/distroless/static-debian13:nonroot

COPY --from=builder /bin/app /app
USER nonroot:nonroot
ENTRYPOINT ["/app"]
