*** Settings ***
Documentation     Sync, as it is in this checkout, in the place that quality/sync/place.sh prepares.
Resource          ../../place.resource
Suite Setup       Open The Place    sync
Suite Teardown    Close The Place

*** Test Cases ***
A copy of 100,000 rows adds up
    [Tags]    case:sync/copy/complete
    Run    sync-load verify sync-bench-blood:8080 red    says=100000

The official service sends the same rows
    [Tags]    case:sync/copy/same
    Run    sync-load verify sync-bench-official:8080 red    says=100000

100 devices connect at once
    [Tags]    case:sync/copy/many
    Run    sync-load copy sync-bench-blood:8080 blue 100

A team sees only its own rows
    [Tags]    case:sync/isolation/own
    Run    sync-load verify sync-bench-blood:8080 blue    says=1000

A team without rows gets none
    [Tags]    case:sync/isolation/none
    Run    sync-load verify sync-bench-blood:8080 nobody    says=0

Without a token there is no data
    [Tags]    case:sync/isolation/no-token
    Run    wget -S -O- --header 'Content-Type: application/json' --post-data '{}' http://sync-bench-blood:8080/sync/stream 2>&1 | grep -c 'server returned error.* 401 '    says=1

A forged token is refused
    [Tags]    case:sync/isolation/forged
    Run    wget -S -O- --header 'Authorization: Token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJyZWQifQ.AAAA' --header 'Content-Type: application/json' --post-data '{}' http://sync-bench-blood:8080/sync/stream 2>&1 | grep -c 'server returned error.* 401 '    says=1

A commit reaches 100 connected devices
    [Tags]    case:sync/live/insert
    Run    sync-load change sync-bench-blood:8080 blue 100
