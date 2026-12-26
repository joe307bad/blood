# The tools that pack Marrow's image and boot it. Nothing in here ends up in the image, apart from
# the console's Alpine files.
FROM alpine:3.22
RUN apk add --no-cache qemu-system-x86_64 cpio squashfs-tools e2fsprogs
