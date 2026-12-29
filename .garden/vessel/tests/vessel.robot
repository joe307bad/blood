*** Settings ***
Documentation     Vessel, as it is in this checkout, in the place that .garden/vessel/place.sh prepares.
Resource          ../../place.resource
Suite Setup       Open The Place    vessel
Suite Teardown    Close The Place

*** Test Cases ***
What the program prints comes out
    [Tags]    case:vessel/run/output
    Run    vessel run --rm localhost:5000/alpine:3.22 echo hi    says=hi

Its exit code comes back
    [Tags]    case:vessel/run/exit-code
    Run    vessel run --rm localhost:5000/alpine:3.22 sh -c 'exit 7'    code=7

It gets its environment
    [Tags]    case:vessel/run/env
    Run    vessel run --rm -e WHO=me localhost:5000/alpine:3.22 sh -c 'echo $WHO'    says=me

It starts in the folder asked for
    [Tags]    case:vessel/run/folder
    Run    vessel run --rm -w /etc localhost:5000/alpine:3.22 pwd    says=/etc

It runs as another user
    [Tags]    case:vessel/run/user
    Run    vessel run --rm -u 1000:1000 localhost:5000/alpine:3.22 id -u    says=1000

Its entrypoint can be replaced
    [Tags]    case:vessel/run/entrypoint
    Run    vessel run --rm --entrypoint /bin/echo localhost:5000/alpine:3.22 instead    says=instead

It can't mount
    [Tags]    case:vessel/isolate/mount
    Run    vessel run --rm localhost:5000/alpine:3.22 mount -t tmpfs t /mnt    code=1

It sees only its own processes
    [Tags]    case:vessel/isolate/processes
    Run    vessel run --rm localhost:5000/alpine:3.22 sh -c 'test $$ = 1 && test $(ls -d /proc/[0-9]* | wc -l) -lt 5 && echo alone'    says=alone

It has a hostname of its own
    [Tags]    case:vessel/isolate/hostname
    Run    test "$(vessel run --rm localhost:5000/alpine:3.22 hostname)" != "$(hostname)" && echo own    says=own

A read-only root stays read-only
    [Tags]    case:vessel/isolate/read-only
    Run    vessel run --rm --read-only localhost:5000/alpine:3.22 touch /x    code=1

Without a network it has only itself
    [Tags]    case:vessel/isolate/no-network
    Run    vessel run --rm --net none localhost:5000/alpine:3.22 sh -c 'ls /sys/class/net | wc -l'    says=1

A memory limit is enforced
    [Tags]    case:vessel/limit/memory
    Run    vessel run --rm --memory 16m localhost:5000/alpine:3.22 sh -c 'head -c 64m /dev/zero | tail'    code=137

A limit on processes is enforced
    [Tags]    case:vessel/limit/pids
    Run    vessel run --rm --pids 8 localhost:5000/alpine:3.22 sh -c 'for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 1 & done; wait' 2>&1 | grep -c fork

One runs in the background, is listed, stopped and removed
    [Tags]    case:vessel/manage/background
    Run    vessel run -d --name e2e-bg localhost:5000/alpine:3.22 sleep 60 && vessel ps | grep e2e-bg && vessel stop e2e-bg && vessel rm e2e-bg    says=e2e-bg

A program can join a running container
    [Tags]    case:vessel/manage/exec
    Run    vessel run -d --name e2e-exec localhost:5000/alpine:3.22 sleep 60 && vessel exec e2e-exec echo joined; vessel kill e2e-exec; vessel rm e2e-exec    says=joined

A folder can be shared, read-only too
    [Tags]    case:vessel/manage/files
    Run    vessel run --rm -v /etc:/given:ro localhost:5000/alpine:3.22 sh -c 'ls /given/passwd; touch /given/x || echo refused'    says=refused

Nothing is left behind
    [Tags]    case:vessel/manage/clean
    Run    ls /data/vessel/containers /data/vessel/tmp /run/vessel | grep -vc -e : -e '^$'    says=0    code=1

An image is fetched and checked
    [Tags]    case:vessel/images/pull
    Run    vessel rmi localhost:5000/alpine:3.22; vessel pull localhost:5000/alpine:3.22 && vessel images    says=alpine

An image that isn't there is an error
    [Tags]    case:vessel/images/missing
    Run    vessel pull localhost:5000/nothing:1    code=125
