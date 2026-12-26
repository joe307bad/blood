# The official OCI runtime conformance suite, built from a pinned commit.
FROM golang:1.25-bookworm AS build
RUN git clone -q https://github.com/opencontainers/runtime-tools /rt && cd /rt && git checkout -q bd3b0bd00f44e15f0f1ff4130c61dbea1b1c56cc && git rev-parse HEAD > /rt/COMMIT \
 && make tool runtimetest validation-executables >/dev/null
FROM debian:bookworm-slim
COPY --from=build /rt /rt
WORKDIR /rt
