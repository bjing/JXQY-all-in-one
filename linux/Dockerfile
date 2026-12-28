# The locked FFmpeg 5.1.2 inline assembly requires binutils older than 2.41.
FROM docker.io/library/ubuntu:22.04

COPY install-dependents.sh /usr/local/share/jxqy/install-dependents.sh
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates ninja-build pkg-config python3 xz-utils \
    && DEBIAN_FRONTEND=noninteractive bash /usr/local/share/jxqy/install-dependents.sh \
        -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY container-entrypoint.sh /usr/local/bin/jxqy-container-entrypoint
WORKDIR /workspace
ENV HOME=/tmp/jxqy-home \
    JXQY_BUILD_ROOT=/workspace/build/docker \
    JXQY_LINUX_DEPENDENCY_ROOT=/workspace/build/docker/dependencies/linux/x86_64
ENTRYPOINT ["bash", "/usr/local/bin/jxqy-container-entrypoint"]
