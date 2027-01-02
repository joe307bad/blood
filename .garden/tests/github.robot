*** Settings ***
Documentation     Garden asks GitHub by itself: .garden/plans/asq74-agent-memory-audit.md, steps 4, 10 and 22. GitHub is a pretended
...               one on this machine. The sessions are real, and their agents call nothing.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/lines.py
Library           steps/asking.py
Suite Setup       Prepare
Suite Teardown    Put Github Away
Test Setup        Everything Is As At First

*** Variables ***
${WORK}           ${ROOT}/target/asking
${OPEN}           ${ROOT}/target/open/Garden.app
${APPS_BUILT}     no

*** Test Cases ***
Within five minutes a new commit takes the green away and a merge is marked, though no agent calls anything
    [Documentation]    These are real minutes.
    [Tags]    case:garden/github/commit    case:garden/github/merge    AC-1    AC-2
    A Session Is Open And Silent
    Somebody Pushes And Somebody Merges
    Within Five Minutes Garden Knows

A merge that a person takes back isn't marked again
    [Documentation]    With the menu of its line in Track, on a Mac. GitHub is asked again after that, and the app stays open.
    [Tags]    case:garden/github/merge    AC-2
    Needs The Apps
    A Session Is Open And Silent
    GitHub Says It Was Merged
    ${app}=    Start Process    ${OPEN}/Contents/MacOS/Garden    --show    track    env:GARDEN_DB=${WORK}/garden.db
    Look Into Mac App    ${app.pid}
    Press    Merged
    Mac Window Should Say    ${app.pid}    github-mac-merged    The shelf    of 1 merged ticket
    The Menu Should Be    The shelf    Merged on
    Choose From The Menu    The shelf
    Mac Window Should Say    ${app.pid}    github-mac-taken-back    No ticket is marked as merged
    It Stays Taken Back
    Mac Window Should Say    ${app.pid}    github-mac-stays    No ticket is marked as merged
    [Teardown]    End Mac App    ${app.pid}

A pull request that goes into another branch doesn't count as merged, and the ticket says where it went
    [Tags]    case:garden/github/elsewhere    AC-3
    A Session Is Open And Silent
    A Pull Request Goes Into Another Branch

A ticket says by itself that main has moved
    [Tags]    case:garden/github/main    AC-4
    A Session Is Open And Silent
    Main Moves

One of six sessions asks for all, twice in a list and once about main, and not at all while nothing is open
    [Tags]    case:garden/github/few    AC-5
    Many Sessions Ask Once    6
    Nothing Is Asked While Nothing Is Open

Everything stays while GitHub refuses or can't be reached, and the ticket says when it was last asked
    [Tags]    case:garden/github/away    AC-6
    A Session Is Open And Silent
    Github Answers No More    refuses
    Github Answers Again
    Github Answers No More    away

*** Keywords ***
Prepare
    Build Garden
    Make A Shop On Github    ${WORK}
