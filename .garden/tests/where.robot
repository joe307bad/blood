*** Settings ***
Documentation     Where a ticket's results come from: a person's own machine, a cloud agent, or both. Two agents hand in real
...               runs of Robot, and the dots are measured in the apps' own pictures without their colours.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/rows.py
Library           steps/dots.py
Library           steps/origins.py
Suite Setup       Prepare
Suite Teardown    Put Away
Test Teardown     Leave Everything

*** Variables ***
${WORK}           ${ROOT}/target/where
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE}          ${ROOT}/target/phone/Garden.app
${ID}             com.joebad.garden
${APPS_BUILT}     no
@{MEANING}        one with a cross has failed    Round is a person's own machine    square a cloud agent
${AWAY}           a cloud agent's machine
${HOME}           a person's own machine

*** Test Cases ***
On a Mac, a dot shows where its results come from and how they went, without its colour
    [Documentation]    Round, square and half of each; full, crossed and hollow. VoiceOver says the same.
    [Tags]    case:garden/origin/looks    AC-1    AC-3    AC-5
    ${app}=    Open The Mac App At    track
    Every Dot On A Mac Looks And Says    ${app.pid}    origin-mac
    # What they mean is below the tickets.
    Mac Scrolls    ${OPEN}    ${WORK}/garden.db    track    origin-mac-meaning    ${MEANING}    2000 scroll 3000

On an iPhone, a dot shows where its results come from and how they went, without its colour
    [Tags]    case:garden/origin/looks    AC-1    AC-3    AC-5
    Look Into The iPhone At    track
    Every Dot On The iPhone Looks And Says    origin-iphone
    Stop Looking In
    iPhone Scrolls    ${WORK}/garden.db    track    origin-iphone-meaning    ${MEANING}    2000 scroll 3000

On a Mac, a round line turns around a dot whichever kind of machine runs its tests, and VoiceOver says which
    [Documentation]    The cloud agent only runs its tests: it doesn't say that it works on the ticket. Then one at home does as well.
    [Tags]    case:garden/origin/runs    AC-2
    ${app}=    Open The Mac App At    track
    A Cloud Agent Runs Tests
    The Outline On A Mac Is    ${app.pid}    new    round    in progress by Helper on ${AWAY}    origin-mac-cloud-runs
    An Agent At Home Works On    new    passed
    The Outline On A Mac Is    ${app.pid}    new    round    Claude on ${HOME}    origin-mac-both-run
    Nobody Works
    Wait Until Keyword Succeeds    20s    1s    No Dot Turns On The Mac
    An Agent At Home Works On    own    passed
    The Outline On A Mac Is    ${app.pid}    own    round    in progress by Claude on ${HOME}    origin-mac-own-runs

On an iPhone, a round line turns around a dot whichever kind of machine runs its tests, and VoiceOver says which
    [Tags]    case:garden/origin/runs    AC-2
    A Cloud Agent Runs Tests
    Wait Until Keyword Succeeds    20s    2s    The iPhone Shows The Run
    The Outline On The iPhone Is    new    round    in progress by Helper on ${AWAY}    origin-iphone-cloud-runs
    An Agent At Home Works On    new    passed
    Wait Until Keyword Succeeds    20s    2s    The iPhone Shows The Run    Claude
    The Outline On The iPhone Is    new    round    Claude on ${HOME}    origin-iphone-both-run

With Reduce Motion the line is a whole circle that stands still, in both apps
    [Tags]    case:garden/apps/working    case:garden/origin/runs    AC-2
    A Cloud Agent Runs Tests
    ${helper}=    Motion Is Reduced On The Mac
    ${app}=    Open The Mac App At    track    env:DYLD_INSERT_LIBRARIES=${helper}
    The Outline On A Mac Is    ${app.pid}    new    still    in progress by Helper on ${AWAY}    origin-mac-still
    Reduce Motion On iPhone    yes
    Wait Until Keyword Succeeds    20s    2s    The iPhone Shows The Run
    The Outline On The iPhone Is    new    still    in progress by Helper on ${AWAY}    origin-iphone-still
    [Teardown]    Run Keywords    Reduce Motion On iPhone    no    AND    Leave Everything

A ticket's page names the agent, the machine, the time and the commit of each gate's results, in both apps
    [Documentation]    Both machines' where there are two, and the older commit where nothing ran at the newest.
    [Tags]    case:garden/origin/page    AC-4
    ${app}=    Open The Mac App At    track/both
    ${day}=    Evaluate    datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')    modules=datetime
    ${commit}=    Run Process    git    rev-parse    --short\=7    main    cwd=${WORK}/shop
    Mac Window Should Say    ${app.pid}    origin-page-mac    Claude on joes-mac, ${HOME}    Helper on cloud-7, ${AWAY}    1 test, ${day}    at ${commit.stdout}
    iPhone Scrolls    ${WORK}/garden.db    track/late    origin-page-iphone    ${{["Claude on joes-mac, a person's own machine", '1 test', 'not the newest']}}    2000 scroll 400

*** Keywords ***
Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
    Make Results From Two Machines    ${WORK}
    Start iPhone    ${PHONE}    ${ID}    ${WORK}/garden.db

Open The Mac App At
    [Arguments]    ${place}    &{more}
    ${app}=    Start Process    ${OPEN}/Contents/MacOS/Garden    --show    ${place}    env:GARDEN_DB=${WORK}/garden.db    &{more}
    Mac Window Should Say    ${app.pid}    origin-opened    Apps
    Reach Into App    ${app.pid}
    Set Test Variable    ${MAC}    ${app.pid}
    RETURN    ${app}

The iPhone Shows The Run
    [Arguments]    ${agent}=in progress by Helper
    ${now}=    Results As They Are Now
    Iphone Uses    ${now}
    Look Into The iPhone At    track
    iPhone Lines Say    ${agent}

Leave Everything
    Nobody Works
    Stop Looking In
    ${mac}=    Get Variable Value    ${MAC}    ${0}
    IF    ${mac}    Close Mac App    ${mac}

Put Away
    Stop Looking In
    Delete iPhone
