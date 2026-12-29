*** Settings ***
Documentation     Marrow, as it is in this checkout, in the place that .garden/marrow/place.sh prepares.
Resource          ../../place.resource
Suite Setup       Open The Place    marrow
Suite Teardown    Close The Place

*** Test Cases ***
PID 1 is Marrow's, and no Docker daemon runs
    [Tags]    case:marrow/boot/init
    Run    sh .garden/marrow/place/machine.sh marrow after true 2000 'ps | grep -c [d]ockerd'    says=0

It gets a network address
    [Tags]    case:marrow/boot/address
    Run    sh .garden/marrow/place/machine.sh marrow after 'grep -q nameserver /etc/resolv.conf' 1 'ip -4 -o addr show eth0 | grep -c 10.0.2.15'    says=1

Its clock is right
    [Tags]    case:marrow/boot/clock
    Run    sh .garden/marrow/place/machine.sh marrow after 'grep -q nameserver /etc/resolv.conf' 8000 'date +%Y'    says=20

A service that dies is started again
    [Tags]    case:marrow/services/restarted
    Run    sh .garden/marrow/place/machine.sh marrow after 'pidof marrow-net' 3000 'kill -9 $(pidof marrow-net); sleep 3; pidof marrow-net | wc -w'    says=2

One pulled from a registry runs
    [Tags]    case:marrow/containers/pull
    Run    sh .garden/marrow/place/machine.sh marrow after 'vessel run --rm alpine:3.22 true' 1 'vessel run --rm alpine:3.22 echo inside'    says=inside
