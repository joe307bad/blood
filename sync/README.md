# Sync

A port of [PowerSync](https://www.powersync.com) to Blood: an offline-first sync engine that keeps a local SQLite database on each device in sync with a shared Postgres database.

Each device works offline against its own SQLite database, and a team of devices syncs through Postgres. Any Blood app can use it. The app gives Sync its own name, so files, headers and certificates carry the product's and not Sync's (`sync.core.Product`).

> [!NOTE]
> PowerSync's [service](https://github.com/powersync-ja/powersync-service), [SQLite core](https://github.com/powersync-ja/powersync-sqlite-core) and SDKs are licensed under Apache 2.0. This port keeps their license and notices, credits the original authors, and marks what we changed. "PowerSync" is JourneyApps' name; this project doesn't use it as its own.

## What exists

| Package | Job |
|---|---|
| `sync.core`, `caps: []` | Sync rules, buckets, checksums, the protocol's messages, and decoding Postgres's change stream |
| `sync.service` | Follows Postgres, streams to clients and writes their uploads, in one process. A library |
| `sync.server` | `sync-service`, the program around it |
| `sync.local` | The device's half: queue of changes, checkpoints applied whole or not at all |
| `sync.client` | Connects the two |
| `sync.load` | The benchmark's clients, which speak to either service |

### Against the official service

Its use cases, [Robot tests and benchmarks](../quality/sync) run beside Postgres, MongoDB and the official service in containers: `robot quality/sync/tests` and `sh quality/bench.sh sync`. Medians on an i7-6700 ([record](../docs/records/sync.json)):

| | Sync | PowerSync |
|---|---|---|
| First copy of 100,000 rows | 9.8 ms | 645.5 ms |
| 100 clients connect, 1,000 rows each | 40.7 ms | 862.9 ms |
| A commit reaches 100 clients | 3.2 ms | 74.3 ms |
| Memory | 120 MB | 383 MB |

**Why the gap is this wide.** Sync keeps every bucket in memory as text that is ready to send, so a first copy is little more than one large write. PowerSync stores buckets on disk in MongoDB and builds each answer from there. That costs time and buys what Sync lacks: a restart without re-reading Postgres, data larger than memory, and several service processes at once.

### Limits

- With Postgres, buckets live in memory only. After a restart the service reads the tables again, and clients download again.
- A subset of the sync rules language; every table needs an `id` column; no compaction; no sync streams.
- Clients must accept NDJSON. The official SDKs weren't tried against this service, nor our client against the official one; only the load client speaks to both.
- No TLS to Postgres: keep the two on a private network. Clients are spoken to encrypted only if the service is given a certificate.

The rest of this page is the original design.

## How PowerSync works

```
   device                                      server side
 ┌──────────────────────┐              ┌──────────────────────────────┐
 │ app                  │   uploads    │ app backend                  │
 │  │ reads/writes      │─────────────▶│ (validates, writes Postgres) │
 │  ▼                   │              └──────────────┬───────────────┘
 │ local SQLite         │                             ▼
 │  ├ synced tables     │              ┌──────────────────────────────┐
 │  └ upload queue      │   streams    │ Postgres (source of truth)   │
 │                      │◀─────────┐   └──────────────┬───────────────┘
 └──────────────────────┘          │                  │ logical replication
                                   │   ┌──────────────▼───────────────┐
                                   └───│ sync service                 │
                                       │ sync rules → buckets         │
                                       │ checkpoints + checksums      │
                                       │ bucket storage (Postgres)    │
                                       └──────────────────────────────┘
```

- **Reads and writes are local.** The app only ever talks to its SQLite database, so it works the same online or offline.
- **Writes go up through the app's own backend.** Local writes land in an upload queue. When online, the client sends them to the app's backend, which validates them and writes to Postgres. The backend decides what's allowed, so conflict rules live in one place.
- **Changes come down through the sync service.** The service reads Postgres's change stream (logical replication), sorts rows into **buckets** according to **sync rules** (which rows each user should get), and streams them to clients.
- **Consistency comes from checkpoints.** The service sends a checkpoint with a checksum per bucket. A client applies data only once a complete, checksum-verified checkpoint has arrived, so the local database never shows a half-synced state.
- **The server always wins in the end.** A client's local change shows immediately, then is replaced by whatever the backend actually stored once that comes back down.

## What we port

| PowerSync part | Blood package | Notes |
|---|---|---|
| `packages/sync-rules` | `sync.rules` (`caps: []`) | Parses sync rules and sync streams, and decides which bucket each row belongs to. Pure, so it's tested on every combination without a database |
| `packages/service-core` | `sync.service` | Checkpoints, bucket checksums, compaction, the streaming sync endpoint, JWT authentication |
| `modules/module-postgres` | `sync.pg` | Reads Postgres logical replication (`pgoutput`) |
| `modules/module-postgres-storage` | `sync.storage` | Bucket storage in Postgres |
| `powersync-sqlite-core` | `sync.client` | The client side: synced tables, upload queue, applying checkpoints, on Blood's own SQLite (`bsqlite`) |
| SDK attachment helpers | `sync.files` | Large files (logs, screenshots, raw samples) synced separately from rows, by content digest, using the shared [`store`](../README.md#shared-architecture) package |

**Not ported:** the MongoDB, MySQL, SQL Server and Convex modules, MongoDB bucket storage, and the RSocket/WebSocket transport. We start with HTTP streaming and Postgres only.

## The gaps Blood leaves

- **No logical replication in `pkg/pg`.** Blood's Postgres client handles queries, transactions, pipelining, `COPY` and `LISTEN`/`NOTIFY`, but not the replication protocol (replication connections, `START_REPLICATION`, `pgoutput` decoding). `sync.pg` adds it on top of `pkg/pg`'s wire encoders. Blood doesn't accept outside pull requests, so this lives in our repository. PowerSync faced the same problem in TypeScript and solved it the same way, with its own customized Postgres wire library (`jpgwire`).
- **`pkg/pg` connects over IPv4 only**, which is fine for a sync service beside its database.
- **Blood's TLS and JWT packages are unaudited.** Until they are, the sync service runs behind a TLS-terminating proxy or on a private network, and signing keys stay on the server.
- **`bsqlite` needs checking against what the client core uses**: triggers on views (`INSTEAD OF`), JSON functions, upserts and `RETURNING`. Its documentation lists all of these as supported; the first milestone proves it with the client's real SQL.

## What Blood adds

- **Model-checked consistency.** The checkpoint and checksum logic, upload queue and bucket compaction are state machines. `pkg/verify` checks that clients going offline, reconnecting, reordering uploads and crashing mid-checkpoint still end up identical to Postgres, and never show partial checkpoints.
- **Deterministic simulation of a whole team.** Many clients, a service and a simulated Postgres run in one test with simulated time and network faults, replayable from a seed.
- **Pure sync rules.** `sync.rules` can't do I/O, so the most security-sensitive part (who gets which rows) is testable in isolation and can't leak data through side effects.
- **One binary per role, as a container.** The sync service is a static Blood binary in a `FROM scratch` image, like everything else in the workspace.

## Compatibility and benchmarks

The goal is **wire compatibility with PowerSync**, which gives us two ways to check the port:

- **Our client against the official service, and the official SDKs against our service.** If PowerSync's own Swift, Kotlin or JavaScript SDK syncs correctly with the Blood service, the protocol is right.
- **Benchmarks of the port against the original.** The official PowerSync service is the baseline: same Postgres, same data, same load profiles. Guardrails cover initial sync time, catch-up after a week offline, end-to-end latency from a Postgres write to every client, and memory per connected client.

## Milestones

1. `sync.client` on `bsqlite`: local synced tables and an upload queue, syncing with the **official** PowerSync service.
2. `sync.rules`: parses PowerSync's sync rules, with tests ported from `packages/sync-rules`.
3. `sync.pg`: logical replication from Postgres, decoded and tested against a real Postgres in a container.
4. `sync.service` and `sync.storage`: the Blood service syncs our client, then the official SDKs.
5. `sync.files` for large attachments.
6. Devices on three machines sync through one team Postgres, including a machine that was offline for days.
7. Benchmarks against the official PowerSync service.
