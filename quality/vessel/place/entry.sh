#!/bin/bash
# Prepares the machine for the tests and benchmarks: cgroups, a registry, a Docker daemon, images, a bundle.
set -eu
mkdir -p /sys/fs/cgroup/init
for p in $(cat /sys/fs/cgroup/cgroup.procs); do echo "$p" > /sys/fs/cgroup/init/cgroup.procs 2>/dev/null || true; done
for c in $(cat /sys/fs/cgroup/cgroup.controllers); do echo "+$c" > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || true; done
mkdir -p /data/{docker,containers,vessel,registry} /run/vessel /var/lib/containers
export VESSEL_ROOT=/data/vessel
cat > /tmp/registry.yml <<Y
version: 0.1
log: { level: error, accesslog: { disabled: true } }
storage: { filesystem: { rootdirectory: /data/registry } }
http: { addr: 127.0.0.1:5000 }
Y
registry serve /tmp/registry.yml >/tmp/registry.log 2>&1 &
dockerd --data-root /data/docker >/tmp/dockerd.log 2>&1 &
for _ in $(seq 100); do docker info >/dev/null 2>&1 && break; sleep 0.2; done
printf '[storage]\ndriver="overlay"\ngraphroot="/data/containers"\nrunroot="/run/containers"\n' > /etc/containers/storage.conf
for i in alpine:3.22 python:3-slim; do
  docker image inspect "localhost:5000/$i" >/dev/null 2>&1 || { docker pull -q "$i"; docker tag "$i" "localhost:5000/$i"; }
  docker push -q "localhost:5000/$i" >/dev/null
  podman pull -q --tls-verify=false "localhost:5000/$i" >/dev/null
  vessel pull "localhost:5000/$i" >/dev/null
done
mkdir -p /bundle/rootfs
docker export "$(docker create localhost:5000/alpine:3.22)" | tar -x -C /bundle/rootfs
( cd /bundle && runc spec && sed -i 's/"terminal": true/"terminal": false/; s/"sh"/"\/bin\/true"/' config.json )
echo "docker $(docker version -f '{{.Server.Version}}'), $(podman --version), $(runc --version | head -1), $(crun --version | head -1)"
exec "$@"
