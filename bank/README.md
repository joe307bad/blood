# Bank

A container registry written in Blood. **Optional:** phase 5 of the [workspace plan](../README.md), started once Vessel can pull and push images.

## Why it's cheap to build here

Bank is mostly made of packages Vessel and Marrow need anyway:

- **`distribution`**: the OCI Distribution API is defined once with `@derive(http.Api)`. Vessel uses the generated client; Bank uses the generated router. They can't drift apart, and the API can be tested end to end without opening a socket (`http.Call.Loopback`).
- **`store`**: the same content-addressed blob store and `kv` metadata store Vessel uses locally.
- **`oci`**: the same manifest and digest types, in a `caps: []` package.

## Design

- **Zero-copy blob serving.** Blobs are immutable and content-addressed, so they're served with `sendfile`/`splice` and kTLS where the kernel allows it, probed with `std.sys.Caps`.
- **Parsing can't touch storage.** Manifests and upload requests are validated in `caps: []` code before anything with `.Fs` sees them.
- **Model-checked upload sessions and garbage collection.** Chunked uploads, concurrent pushes of the same blob and mark-and-sweep GC are state machines checked with `pkg/verify`.
- **Embeddable.** The same server runs as a standalone registry or inside Marrow as a local pull-through cache.

## Milestones

1. `vessel push` and `vessel pull` against a local Bank.
2. Pass the [OCI distribution-spec conformance suite](https://github.com/opencontainers/distribution-spec/tree/main/conformance); publish the result with the command that produced it.
3. Bank stores the workspace's own images, and CI pulls from it.
4. Pull-through caching of Docker Hub.
5. Benchmarks against [`distribution`](https://github.com/distribution/distribution) and [`zot`](https://github.com/project-zot/zot): blob throughput, manifest latency, memory.

## Caveat

Blood's TLS is unaudited. Until it is, run Bank behind a TLS-terminating proxy, or only on trusted networks.
