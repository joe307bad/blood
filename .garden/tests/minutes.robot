*** Settings ***
Documentation     Where the minutes of a ticket's last run went, so that whoever waits for tests knows what to make quicker; and a
...               ticket that doesn't wait for a full run.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/dots.py
Library           steps/teamwork.py
Library           steps/minutes.py
Suite Setup       Prepare
Suite Teardown    Delete iPhone

*** Variables ***
${WORK}           ${ROOT}/target/minutes
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE}          ${ROOT}/target/phone/Garden.app
${ID}             com.joebad.garden
${APPS_BUILT}     no

*** Test Cases ***
A run says how long it waited, built, set things up and tested, and so does its ticket
    [Documentation]    To the agent that hands it in and to one that reads the ticket. A ticket without such a run says nothing.
    [Tags]    case:garden/guided/minutes    AC-7
    Every Part Is As Long As It Was    ${SAID}
    Picture Of    ${TEST NAME}    minutes-agent    What an agent reads    its last run took ${SAID}

On a Mac, a ticket's page says last where the minutes of its last run went
    [Tags]    case:garden/guided/minutes    AC-7
    ${app}=    Start Process    ${OPEN}/Contents/MacOS/Garden    --show    track/quick    env:GARDEN_DB=${WORK}/garden.db
    Mac Window Should Say    ${app.pid}    minutes-mac    Last run took    until the tests started    of setup    of tests
    [Teardown]    Close Mac App    ${app.pid}

On an iPhone, a ticket's page says last where the minutes of its last run went
    [Tags]    case:garden/guided/minutes    AC-7
    iPhone Scrolls    ${WORK}/garden.db    track/quick    minutes-iphone    ${{['Last run took', 'of setup', 'of tests']}}    2000 scroll 9000

A ticket's run is let in between two tests of a full run, which then goes on with the next
    [Documentation]    Each test notes when it began and ended: every one ran once, and none beside the ticket's. A file with a setup is
    ...                finished first, and one that starts meanwhile waits before its setup.
    [Tags]    case:garden/guided/let-in    AC-5
    ${seen}=    A Ticket Is Tested While A Full Run Goes On    ${ROOT}/target/let-in
    Picture Of    ${TEST NAME}    minutes-let-in    What both agents read    ${seen}

*** Keywords ***
Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
    ${said}=    Run A Test That Waits Builds And Sets Up    ${WORK}
    Set Suite Variable    ${SAID}    ${said}
    Start iPhone    ${PHONE}    ${ID}    ${WORK}/garden.db
