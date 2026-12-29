# Vessel and the tools it is measured against, on one machine, sharing nothing with the host's
# own Docker. The registry is local, so a pull measures the client and not the network.
FROM registry:2.8.3 AS registry
FROM docker:29-dind
RUN apk add --no-cache podman crun runc bash coreutils procps findutils git
COPY --from=registry /bin/registry /usr/local/bin/registry
COPY entry.sh memory.sh /bench/
RUN chmod +x /bench/*.sh
WORKDIR /src
ENTRYPOINT ["/bench/entry.sh"]
