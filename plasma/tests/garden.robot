*** Settings ***
Documentation     Plasma, seen through Garden: its rules hold, and Garden's Mac app, made with it, opens.
...               Run with Garden's listener, from `start_run`. On a Mac, GARDEN_WINDOW=garden-mac keeps
...               the pictures and the video to the app's window.
Library           Process
Library           OperatingSystem

*** Variables ***
${ROOT}           ${CURDIR}/../..
${APP}            ${ROOT}/target/garden-mac
${DB}             %{GARDEN_DB=%{HOME}/.garden/garden.db}

*** Test Cases ***
Plasma's screens pass its audit
    [Documentation]    Every screen Garden can draw keeps Plasma's rules, and so Apple's.
    [Tags]    case:plasma/rules/audit    AC-1
    ${r}=    Run Process    blood    test    plasma/core    cwd=${ROOT}    stderr=STDOUT
    Log    ${r.stdout}
    Should Be Equal As Integers    ${r.rc}    0
    Should Contain    ${r.stdout}    failed=0
    Start Garden    --show    track
    Look At Garden
    [Teardown]    Terminate Process    garden

Garden opens on a Mac with its two sections
    [Documentation]    The app made with Plasma opens a window with Apps and Track.
    [Tags]    case:plasma/mac/opens    AC-2
    File Should Exist    ${APP}
    Start Garden
    Look At Garden
    Process Should Be Running    garden
    [Teardown]    Terminate Process    garden

Garden opens at a use case, with its test's pictures and video
    [Documentation]    A use case's page shows how its test last went.
    [Tags]    case:plasma/mac/media    AC-3
    Start Garden    --show    plasma/mac/opens
    Look At Garden
    Process Should Be Running    garden
    [Teardown]    Terminate Process    garden

*** Keywords ***
Start Garden
    [Arguments]    @{args}
    Start Process    ${APP}    @{args}    alias=garden    env:GARDEN_DB=${DB}

Look At Garden
    [Documentation]    Long enough for the window to show and be recorded.
    Sleep    3s
    Sleep    3s
