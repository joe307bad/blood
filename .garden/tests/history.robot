*** Settings ***
Documentation     The history of tickets, for the Monitor page and for study: .garden/plans/yv4x3-monitor-page.md.
Resource          steps/garden.resource
Library           steps/asking.py
Suite Setup       Prepare
Suite Teardown    Put Github Away
Test Setup        Everything Is As At First

*** Variables ***
${WORK}           ${ROOT}/target/history

*** Test Cases ***
Everything that happens to a ticket is kept, with when, who and where, and is read in parts and as a file
    [Tags]    case:garden/history/kept    case:garden/history/read    AC-7    AC-8
    A Ticket Goes Its Way
    All Of It Is In The History
    An Agent Reads It In Parts
    A Person Saves It As A File

The history alone tells how long forty made-up tickets took, and how often each turned back
    [Tags]    case:garden/history/course    AC-9
    A Made Up Year Has Known Answers

Two computers of a team have the same history, and count a merge that both found out once
    [Documentation]    An older Garden, if one is installed here, works in the same team and takes nothing away.
    [Tags]    case:garden/history/shared    AC-10
    Needs Java
    Two Computers Share It
    ${here}=    Older Garden Is Here
    Skip If    not $here    No older Garden is installed here
    An Older Garden Keeps It

*** Keywords ***
Prepare
    Build Garden
    Make A Shop On Github    ${WORK}
