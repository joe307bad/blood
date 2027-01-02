*** Settings ***
Documentation     Saving while many sessions are open: .garden/plans/cxut6-saves-get-a-turn.md. Each session is a real
...               `garden mcp` in a checkout of its own, and all share one database with many tickets.
Resource          steps/garden.resource
Library           steps/saves.py
Library           steps/teamwork.py
Suite Setup       Build Garden
Test Teardown     Everything Is Closed

*** Test Cases ***
Ten sessions save at once while others read all the time, and every save gets through within two seconds
    [Tags]    case:garden/agents/saving    AC-1    AC-2
    Sessions Are Open    10
    Others Read Without A Pause    6
    ${told}=    Every Save Gets Through    6
    Picture Of    ${TEST NAME}    saves-at-once    Ten sessions, and six others that read without a pause    ${told}

Helpers of ten sessions read nothing while nothing changes, and one of them watches the plans of all
    [Documentation]    When that one is killed, another goes on.
    [Tags]    case:garden/agents/saving    AC-3    AC-4
    Sessions Are Open    10
    Every Plan Reaches Its Ticket    Written in a file
    Nothing Is Read While Nothing Changes
    The Watcher Is Killed
    Every Plan Reaches Its Ticket    Written after that

A save that can't be done says so, is kept, and works later
    [Tags]    case:garden/agents/saving    AC-5
    Sessions Are Open    1
    Somebody Holds The Data
    ${said}=    A Save Is Refused Plainly And Kept
    Picture Of    ${TEST NAME}    saves-not-saved    What the agent is told after its save_ticket    ${said}
    It Is Free Again
    The Same Works Later

Sessions of an older Garden keep working beside the new one
    [Tags]    case:garden/agents/saving    AC-6
    ${here}=    Older Garden Is Here
    Skip If    not $here    No older Garden is installed here
    Sessions Are Open    3    older=3
    Every Plan Reaches Its Ticket    Written beside an older one    within=30
    Every Save Gets Through    4    within=20
