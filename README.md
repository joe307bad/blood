# blood

Building native Apple apps and rethinking containers from the ground up in [Blood](https://github.com/anomalyco/blood), a new systems language with compile-time capabilities, ownership checking and testable services.

| Order | Code name | What it is | Folder |
|---|---|---|---|
| 1 | **Plasma** | A Blood package for native iOS and macOS apps with Liquid Glass, where Apple's Human Interface Guidelines are enforced by the compiler | [joe307bad/plasma](https://github.com/joe307bad/plasma), fetched as a package |
| 2 | **Garden** | Our software factory: a native Mac and iOS app, built with Plasma, that holds plans, gates and evidence while agents build and test, with a video and screenshots of every Robot test | [`garden/`](garden/README.md) |
| 3 | **Sync** | A Blood port of PowerSync: offline-first sync between local SQLite databases and a shared Postgres. Garden uses it to sync a team of instances | [`sync/`](sync/README.md) |
| 4 | **Vessel** | Docker, rewritten in Blood | [`vessel/`](vessel/README.md) |
| 5 | **Marrow** | BurmillaOS, rewritten in Blood with a focus on performance | [`marrow/`](marrow/README.md) |
| 6 | **Bank** | A container registry (optional) | [`bank/`](bank/README.md) |

## Where it stands

A first version of steps 1 to 5 exists, all in Blood. Medians, less is better; each README has the command, the full table and what the rival does that ours doesn't.

| | Ours | Rival | Record |
|---|---|---|---|
| **Plasma**: app launch to window | 590 ms | TextEdit 724 ms | [plasma](docs/records/plasma.json) |
| **Plasma**: app memory | 24.8 MB | TextEdit 33.8 MB | |
| **Sync**: first copy of 100,000 rows | 9.8 ms | PowerSync 645.5 ms | [sync](docs/records/sync.json) |
| **Sync**: a commit reaches 100 clients | 3.2 ms | PowerSync 74.3 ms | |
| **Vessel**: `run --rm` | 13.6 ms | Docker 288.9 ms, Podman 180.0 ms | [vessel](docs/records/vessel.json) |
| **Vessel**: the OCI runtime | 7.8 ms | crun 14.4 ms, runc 45.3 ms | |
| **Marrow**: power-on until containers run | 1.75 s | BurmillaOS 10.70 s | [marrow](docs/records/marrow.json) |
| **Marrow**: idle memory | 163 MB | BurmillaOS 695 MB | |

Garden produced every number and refuses a release when a limit doesn't clearly hold. Its gates run in [`bench.yml`](.github/workflows/bench.yml) and on a Mac with `checks plasma`. The documentation and the story with pictures are in [`site/`](site): `cd site && npm install && npm run dev`.

**What we're working on** is planned in Garden by agents, over MCP: getting Plasma production ready.

**What must work** for each step to be finished is in [`checks.toml`](checks.toml): applications, their scenarios and the use cases of each, with a test for every one that has been built. Garden's own are in [`.garden`](.garden/garden.toml), with their Robot tests. `checks checks.toml` ([`tools/checks`](tools/checks)) runs them and says how far each is. None is feature complete yet, and the list says what is missing. Agents drive all of it [over MCP](garden/README.md#for-agents).

The names are only names: `sh tools/rename.sh sync relay` [changes one everywhere](garden/README.md#changing-names).

Not done: Bank, and the limits each README lists. The plan below is the original one, and differs where building taught us better. Most of all, **Plasma has no Swift**: Blood calls AppKit and UIKit itself.

Why the names: **plasma** is the clear, translucent part of blood, like Liquid Glass. A **garden** is many different plants tended into one healthy whole, as good software is many parts tested and tuned together. A **vessel** carries blood, the way a container carries a process. **Marrow** is where blood is made: the base of the system that everything else grows from. A blood **bank** stores blood until it's needed, the way a registry stores images.

> [!WARNING]
> Blood is pre-alpha (this plan was written against v0.0.23, December 2026). It has no backward compatibility before 1.0, its ownership checker has known gaps, and its TLS and cryptography are unaudited. Everything here is an experiment until Blood stabilizes.

---

## Order of work

**Plasma and Garden come first.** Garden is the tool we build the rest with, and Plasma is what Garden is built with:

```
Plasma ──builds──▶ Garden ──verifies e2e and performance of──▶ Vessel, Marrow, Bank
   ▲                 │
   └──first customer─┘   (Garden's needs decide Plasma's priorities)
```

- **Plasma** turns Apple's Human Interface Guidelines into types, capabilities and compile-time checks, so a Blood app that compiles already follows most of them.
- **Garden** is Plasma's first real app, and the factory floor for everything after: it runs end-to-end tests and benchmarks on every platform, holds each product to its performance guardrails, and decides when a release is ready. It isn't specific to this workspace: the same app would verify an online store or a backend API.
- **Vessel, Marrow and Bank** start once Garden can run their end-to-end tests: Linux VMs for containers, QEMU boots for Marrow, conformance suites for both.

There's a bootstrap problem: Garden needs Plasma, and Plasma needs QA. It's solved by starting Garden as a command-line tool with no interface (Phase 0), which runs Plasma's checks from day one and gets a Plasma interface once Plasma can draw one.

---

## Apple apps: Plasma and Garden

See [Plasma's README](https://github.com/joe307bad/plasma) and [`garden/README.md`](garden/README.md) for the full designs. In short:

- **Plasma draws with AppKit and UIKit**, called straight from Blood, so apps get real Liquid Glass and Apple's own controls.
- **"Enforced by the compiler" means four kinds of check**, from strongest to weakest: types that can't express a violation, linear types, package capabilities, and compile-time evaluation of constant values. Rules that depend on layout or real content (tap target sizes, contrast, truncation at large text sizes) run as tests, and Garden runs those on every change. Plasma's README lists which rule lands where.
- **Garden's Mac app is the control room; the iOS app is a companion** for status, failure notifications and approvals. Both share a Blood core.
- **Garden works for any product.** A product describes its end-to-end scenarios, load profiles, guardrails and comparison baselines in one file. For Vessel that means container start latency against `runc` and `crun`; for an online store it would mean checkout latency under holiday traffic.

---

## Containers: Vessel, Marrow and Bank

### The thesis

Docker and BurmillaOS were designed around what Go and C made easy in 2013–2018. Blood makes different things easy, and some of them change the architecture, not just the language:

| Blood feature | What it unlocks for containers |
|---|---|
| **Per-package capabilities** (`caps`, `needs`, FFI gating) | The compiler proves which code can touch the kernel, the network or the file system. Privilege separation becomes a build-time fact, not a code-review hope. |
| **Services and `provide`** | The whole kernel boundary is one service with a live layer and a simulated layer. Most of the runtime is developed and tested on a Mac, without root or a VM. |
| **Linear types** (`std.os.Fd` is already linear) | Mounts, namespaces, cgroups and containers become values that must be released exactly once. Leaked mounts and orphaned cgroups turn into compile errors. |
| **Structured concurrency** (`scope`, `race`, `with_timeout`, cancellation) | Container supervision maps directly onto the language: "SIGTERM, wait 10 seconds, then SIGKILL" is a `with_timeout`, and stopping a pod is cancelling a scope. |
| **Model checking** (`pkg/verify`) and property tests | Lifecycle state machines, restart policies, garbage collection and upload sessions get proofs over every reachable state, not just example tests. |
| **Deterministic simulation** (`Tasks.Deterministic`, `SimClock`, `std/sim`) | Races and timeouts in the supervisor are reproducible with a seed and a replay token. |
| **io_uring, kTLS, sendfile/splice, probed with `std.sys.Caps`** | Fast paths for image pulls, layer unpacking and blob serving, with clean fallbacks when a kernel or seccomp policy refuses them. |
| **Static musl builds, no garbage collector, no runtime** | Small, fast-starting binaries suitable for PID 1 and an initramfs-only userland. |
| **Batteries** (`tar`, gzip/zstd, SHA-256 with CPU acceleration, `kv` LSM store, `http`, `grpc`, `yaml`, `otel`) | Most of what a container stack needs already exists in pure Blood. |

#### What Blood doesn't have (yet)

- **No Linux container primitives in `std`.** There are no bindings for `clone3`, `unshare`, `setns`, `mount`, `pivot_root`, cgroup v2, seccomp, Landlock or capabilities. We write these ourselves, in one small package (see `sys` below), using the same raw-syscall pattern `std/sys/uring.blood` already uses.
- **No WebAssembly runtime.** Blood compiles *to* WebAssembly but can't run it, so Wasm workloads are out of scope for now.
- **Linux is required to run containers.** Development works on macOS through the simulated kernel layer, but real containers need a Linux VM (Lima, OrbStack or UTM) or a Linux machine.

---

### Shared architecture

Vessel, Marrow and Bank live in one Blood workspace and share packages. Each package's `caps` is the whole point: it shows, and the compiler enforces, exactly what that code may do.

```
                     ┌──────────────────────────────────────────────┐
                     │  sys   — the ONLY package with FFI            │
                     │  raw syscalls: clone3, mount, pivot_root,     │
                     │  cgroup v2, seccomp, landlock, pidfd          │
                     │  exposes: service Kernel { ... }              │
                     │  layers:  Kernel.Live  /  Kernel.Sim          │
                     └──────────────────────────────────────────────┘
                                        ▲ needs { Kernel }
  ┌──────────────┐   ┌──────────────┐   │   ┌──────────────┐   ┌──────────────┐
  │ oci          │   │ layer        │   │   │ runtime      │   │ distribution │
  │ caps: []     │   │ caps: []     │   │   │ caps: [...]  │   │ caps: [.Net] │
  │ image/runtime│   │ untrusted    │   │   │ create, run, │   │ registry     │
  │ spec types,  │   │ tar + gzip/  │   │   │ supervise,   │   │ client and   │
  │ digests      │   │ zstd → a     │   │   │ stop         │   │ server API   │
  └──────────────┘   │ plan of file │   │   └──────────────┘   │ (one @derive)│
                     │ operations   │   │                      └──────────────┘
                     └──────────────┘   │
          ┌─────────────────────────────┼──────────────────────────────┐
          ▼                             ▼                              ▼
   ┌─────────────┐              ┌──────────────┐                ┌────────────┐
   │   Vessel    │              │   Marrow     │                │    Bank    │
   │ CLI + store │              │ PID 1 + OS   │                │  registry  │
   └─────────────┘              └──────────────┘                └────────────┘
```

| Package | `caps` | Job |
|---|---|---|
| `sys` | FFI (`syscall` and a short symbol list) | The only code that talks to the kernel. Thin, audited, with linear handle types. Everything above it is safe Blood. |
| `oci` | `[]` | OCI image and runtime spec types, digests, manifest and config parsing. Pure: it can't do I/O at all. |
| `layer` | `[]` | Reads untrusted layer tarballs and returns a *plan* of file operations. It can't write a file, so a path-traversal bug in the parser can't escape the rootfs. A separate small applier with `.Fs` carries out the plan after checking it. |
| `runtime` | `.Process`, `.Clock`, `.Fs` + `needs { Kernel }` | Container lifecycle and supervision, as an OCI runtime (`create`, `start`, `kill`, `delete`, `state`). |
| `store` | `.Fs` | Content-addressed blob store plus metadata in `kv`. Built first for Garden's run records, then shared by Vessel, Marrow and Bank. |
| `distribution` | `.Net` | OCI Distribution API, defined once with `@derive(http.Api)` to get both the client (Vessel, Marrow) and the router (Bank). |

#### Three ideas that come out of this

1. **"Functional core, privileged shell", enforced by the compiler.** Parsing untrusted input (tarballs, manifests, configs, registry responses) happens in `caps: []` packages. The code that has real power is small and separately reviewable. In Docker that boundary exists only by convention.
2. **The kernel is a service, so the whole stack runs in simulation.** With `provide { Kernel.Sim, std.sys.MemFs, std.tasks.Tasks.Deterministic }`, a test can pull an image, create a container, kill it mid-start and check that every mount and cgroup was released, on a Mac, in milliseconds, with a replayable seed. Only a thin layer of integration tests needs real Linux.
3. **No daemon chain.** Docker runs `dockerd → containerd → containerd-shim → runc`: four processes talking gRPC. Blood's structured concurrency and capability boundaries let one process supervise containers safely, with an optional small per-container monitor only where it's needed for crash isolation. Fewer processes means faster starts and less to break.

---

## Every component builds and runs as a container

Every part of this workspace that can run on Linux is built and run as an OCI container image, from the first day. The same images run on a laptop, in CI and under Garden.

| Component | Image | Runs as |
|---|---|---|
| Blood toolchain | `blood-toolchain`: the pinned Blood release plus Clang, verified by checksum | The build environment for every other image |
| `plasma.core` and `plasma.hig.audit` | Test image | Headless HIG checks (the view description and layout have no Apple code) |
| Garden's runner, load generator and server | `garden` | Runs tests and benchmarks, and serves the API the Mac and iOS apps talk to |
| Vessel | `vessel` | The CLI and runtime (privileged, to create containers) |
| Marrow | `marrow-build` | Builds the boot image; boot tests run in QEMU inside a container |
| Bank | `bank` | The registry |
| Sync service, Garden backend, Postgres | `sync`, `garden-backend`, `postgres` | The team hub that Garden instances sync through |

**Small, reproducible images.** Blood builds static Linux binaries against musl, so release images are `FROM scratch` with one binary in them: no shell, no package manager, nothing to patch. Builds run inside `blood-toolchain`, so a laptop and CI produce the same image.

**The projects build each other.** Docker or Apple's `container` tool builds and runs the images at first. Once Vessel can, it takes over: Vessel builds and runs the workspace's images, including its own, and Bank stores them. Marrow boots them as its system services. This self-hosting is a milestone for each project, not an afterthought.

**What can't be a container.** Plasma's SwiftUI renderer and the Garden Mac and iOS apps are Apple apps: they're built with Xcode and only run on macOS and iOS, so they build on a Mac and run there or in the iOS simulator. Containers can't host them, and Apple's license limits macOS to Apple hardware. Everything they depend on that isn't Apple-specific (Plasma's core, Garden's core, runner and server) still builds and runs as a container.

---

## Plan

Each phase ends with something that works on its own and can be measured.

### Phase 0: Ground work

- [x] Pick code names and write this plan
- [ ] Install Blood v0.0.23 and pin it in `workspace.blood`; install Xcode 26 for the Liquid Glass SDKs
- [ ] Workspace skeleton: `workspace.blood` with empty `plasma.*` and `garden.*` packages, their `caps` set
- [ ] `garden` command-line tool, first version: runs `blood check`, `blood lint` and `blood test` across the workspace and records results
- [ ] `blood-toolchain` container image (pinned Blood release, checksum-verified) and a `garden` image built inside it
- [ ] CI: the same checks on GitHub Actions, on a macOS runner and in `blood-toolchain` on Linux

### Phase 1: Plasma on macOS

- [ ] `plasma.core`: the typed view description, design tokens and SF Symbols as an enum
- [ ] SwiftUI renderer for macOS, connected through `blood-swift`
- [ ] Compile-time HIG rules: types, linear types, capabilities, constant checks (see [Plasma's README](https://github.com/joe307bad/plasma#what-the-compiler-refuses))
- [ ] `plasma.hig.audit`: layout-dependent HIG rules as tests, run headless
- [ ] **Milestone:** a macOS window with a sidebar, toolbar and Liquid Glass, written only in Blood
- [ ] **Measure:** every compile-time rule has a test proving a violating program is refused

### Phase 2: Garden, the software factory

- [ ] Product definition file: end-to-end scenarios, load profiles, guardrails, baselines
- [ ] Runner for end-to-end tests across containers, macOS, iOS simulators, Linux VMs and QEMU
- [ ] Benchmark engine: interleaved runs against baselines, with statistics that separate real regressions from noise
- [ ] Built-in load generator with open-loop schedules, so slow responses can't hide in the results
- [ ] Guardrails: a release is ready only when every guardrail holds; history, flaky-test detection, one-click replay of failures
- [ ] The shared `store` package, and immutable run records recording what ran, the result, and where and how it ran
- [ ] **Sync**, the PowerSync port (see [`sync/README.md`](sync/README.md)): client on `bsqlite`, sync rules, Postgres logical replication, the sync service
- [ ] Team sync for Garden: every instance works offline and syncs through a team Postgres
- [ ] Garden for macOS on Plasma
- [ ] Plasma's iOS renderer, then the Garden iOS companion (status, notifications, approvals)
- [ ] Every QA job runs in a container, except the Apple app builds and simulator tests
- [ ] **Milestone:** Garden verifies its own releases and Plasma's
- [ ] **Milestone:** two developer machines and a dedicated benchmark machine share results through Sync and Postgres, one after days offline, and release gates count performance only from the benchmark machine
- [ ] **Measure:** Sync benchmarked in Garden against the official PowerSync service
- [ ] **Milestone:** a sample non-Blood product (a small online store with an API) verified end to end with guardrails, proving Garden isn't tied to this workspace
- [ ] **Measure:** Garden passes `plasma.hig.audit` on Mac, iPhone and iPad

### Phase 3: Vessel runtime, the `runc` replacement

- [ ] Add Lima VMs (Linux arm64, cgroup v2) to Garden's QA runner
- [ ] `sys`: namespaces, mounts, `pivot_root`, cgroup v2, `pidfd`, with linear handle types and a `Kernel.Sim` layer
- [ ] `runtime`: OCI runtime commands against an unpacked bundle
- [ ] Model-check the container lifecycle state machine with `pkg/verify`
- [ ] **Milestone:** `vessel-runc run` boots an unpacked Alpine bundle inside Lima
- [ ] **Measure:** pass rate on [opencontainers/runtime-tools](https://github.com/opencontainers/runtime-tools) validation; start latency against `runc`, `crun` and `youki`

### Phase 4: Vessel images and CLI

- [ ] `oci`, `layer`, `store`, `distribution` client: pull from Docker Hub and GHCR
- [ ] Overlay filesystem snapshots; io_uring-backed parallel layer unpacking
- [ ] `vessel pull`, `vessel run`, `vessel ps`, `vessel stop`, `vessel rm`, `vessel images`
- [ ] **Milestone:** `vessel run alpine echo hi` from a cold start
- [ ] **Milestone:** Vessel builds and runs the workspace's own images, including `vessel`, `garden` and `blood-toolchain`, replacing Docker in CI
- [ ] **Measure:** pull and unpack time, and cold `run` time, against Docker and Podman

### Phase 5: Marrow, the performance-focused OS

- [ ] Add QEMU boot tests (serial console checks) to Garden's QA runner
- [ ] PID 1 written in Blood, embedding Vessel's runtime as a library (no System Docker)
- [ ] Boot in QEMU with a stock kernel and an initramfs of static Blood binaries
- [ ] System services as containers, started in parallel from a dependency graph
- [ ] BurmillaOS-compatible `cloud-config` and a `ros`-style config tool
- [ ] **Milestone:** boot to a console container in QEMU
- [ ] **Milestone:** Marrow runs Garden's runner, Vessel and Bank as its system containers
- [ ] **Measure:** kernel-to-console time and idle memory, against BurmillaOS on the same VM

### Phase 6: Bank, the registry (optional)

- [ ] OCI Distribution server using the shared `distribution` and `store` packages
- [ ] **Milestone:** `vessel push` and `vessel pull` against a local Bank
- [ ] **Milestone:** Bank stores the workspace's own images, and CI pulls from it
- [ ] **Measure:** [OCI distribution-spec conformance](https://github.com/opencontainers/distribution-spec/tree/main/conformance) and blob throughput against `distribution` and `zot`

### Later

- Atomic A/B upgrades for Marrow
- Running Bank inside Marrow as a local pull-through cache
- Rootless containers
- Kubernetes CRI support for Vessel

---

## Ground rules

- **Measure, don't claim.** Every performance or conformance number in a README links to the command that produced it. No "100% passing" without a reproducible run.
- **The kernel boundary stays small.** New FFI goes in `sys` only, and every syscall gets a simulated equivalent in `Kernel.Sim`.
- **Untrusted input goes through `caps: []` code first.**
- **Pin the Blood version** and upgrade on purpose, with `blood rewrite` where possible.
- **Everything that runs on Linux ships as a container image**, built inside `blood-toolchain`. Only the Apple apps build outside a container.
- **Plasma rules have no silent exceptions.** An app that needs to break a HIG rule says so in its manifest, where review can see it.

## Development

```sh
# Blood (macOS 15+ arm64 or Linux x86-64-v3/arm64); read install.sh before running it
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"

# Linux VM for real-kernel tests and Linux containers (macOS)
brew install lima && limactl start --name=blood template://default

# Apple apps: Xcode 26 or newer, from the Mac App Store
```
