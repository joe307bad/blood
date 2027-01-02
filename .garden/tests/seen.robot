*** Settings ***
Documentation     Results turn a gate green only if Garden's listener saw the tests run, as they were committed. Others are kept, and
...               say why they don't count.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/dots.py
Library           steps/teamwork.py
Library           steps/seeing.py
Suite Setup       Prepare
Suite Teardown    Delete iPhone

*** Variables ***
${WORK}           ${ROOT}/target/seen
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE}          ${ROOT}/target/phone/Garden.app
${ID}             com.joebad.garden
${APPS_BUILT}     no
@{UNSEEN}         passed, but doesn't count    Garden didn't see it run
@{CHANGED}        passed, but doesn't count    1 file wasn't as committed    tests/changed.robot

*** Test Cases ***
Results that no run wrote are kept, and turn no gate green
    [Tags]    case:garden/seen/counts    AC-1    AC-2
    Shown    hand-written

Results of changed files or of another commit are kept, and turn no gate green
    [Tags]    case:garden/seen/counts    AC-1    AC-3
    Shown    uncommitted

Results without a turn are filed under the version that ran, or refused
    [Tags]    case:garden/seen/turnless    AC-4
    Shown    no-turn

A ticket that was green before the update stays green
    [Tags]    case:garden/seen/older    AC-5
    Shown    before-update

Each part of a run counts by itself
    [Tags]    case:garden/seen/anywhere    AC-6
    Shown    parts

Results from a cloud agent's machine count for the version that ran there
    [Tags]    case:garden/seen/anywhere    AC-4    AC-6
    Shown    cloud

On a Mac, a ticket's page says why a test that passed doesn't count
    [Tags]    case:garden/seen/why    AC-2    AC-3
    The Mac Says    track/unseen    seen-mac-unseen    @{UNSEEN}
    # The path is broken over two lines here, after its slash, which the Mac's reader of text takes for a letter. The iPhone has it whole.
    The Mac Says    track/changed    seen-mac-changed    passed, but doesn't count    1 file wasn't as committed    changed.robot

On an iPhone, a ticket's page says why a test that passed doesn't count
    [Tags]    case:garden/seen/why    AC-2    AC-3
    iPhone Scrolls    ${WORK}/garden.db    track/unseen    seen-iphone-unseen    ${UNSEEN}    2000 scroll 400
    iPhone Scrolls    ${WORK}/garden.db    track/changed    seen-iphone-changed    ${CHANGED}    2000 scroll 400

*** Keywords ***
Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
    Make Results Seen And Unseen    ${WORK}
    Start iPhone    ${PHONE}    ${ID}    ${WORK}/garden.db

Shown
    [Arguments]    ${scene}
    ${said}=    Check    skipped.sh    ${scene}
    Picture Of    ${TEST NAME}    seen-${scene}    What was shown    ${said}

The Mac Says
    [Arguments]    ${place}    ${picture}    @{words}
    ${app}=    Start Process    ${OPEN}/Contents/MacOS/Garden    --show    ${place}    env:GARDEN_DB=${WORK}/garden.db
    Mac Window Should Say    ${app.pid}    ${picture}    @{words}
    [Teardown]    Close Mac App    ${app.pid}
