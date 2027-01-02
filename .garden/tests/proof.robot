*** Settings ***
Documentation     What proves each of a ticket's criteria, and what was changed or taken away: tickets yf5h6 and yrf45.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/dots.py
Library           steps/proving.py
Suite Setup       Prepare
Suite Teardown    Put Devices Away
Test Setup        Begin Afresh

*** Variables ***
${WORK}           ${ROOT}/target/proof
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE_APP}      ${ROOT}/target/phone/Garden.app

*** Test Cases ***
A ticket without use cases shows no test under its criteria, to an agent and on a Mac
    [Tags]    case:garden/proof/own    AC-1
    Nothing Proves A Ticket Without Use Cases    mac

A ticket without use cases shows no test under its criteria on an iPhone
    [Tags]    case:garden/proof/own    AC-1
    Nothing Proves A Ticket Without Use Cases    phone

Under a criterion are only tests of the ticket's own use cases, to an agent and on a Mac
    [Tags]    case:garden/proof/own    AC-2
    Only Its Own Tests Are Shown    mac

Under a criterion are only tests of the ticket's own use cases on an iPhone
    [Tags]    case:garden/proof/own    AC-2
    Only Its Own Tests Are Shown    phone

Each gate of a ticket from an older Garden says what it said there
    [Documentation]    The Garden that is installed on this machine makes the tickets, and both check them.
    [Tags]    case:garden/proof/same    AC-3    AC-5
    Needs An Older Garden
    Gates From Before Stay

A ticket from before says which criteria have no test, on a Mac and on an iPhone
    [Tags]    case:garden/proof/same    AC-5
    Needs An Older Garden
    An Older Ticket Says What It Lacks    mac
    Begin Afresh
    An Older Ticket Says What It Lacks    phone

Scenario passed waits until each criterion of a new ticket has a passed test
    [Tags]    case:garden/proof/each    AC-1
    Each Criterion Needs A Passed Test

The gate names the criterion without a test on a Mac and on an iPhone
    [Tags]    case:garden/proof/each    AC-1
    The Gate Names It In The App    mac
    Begin Afresh
    The Gate Names It In The App    phone

A person says on a Mac that no test can prove a criterion, and takes it back
    [Tags]    case:garden/proof/person    AC-2
    A Person Decides    mac

A person says on an iPhone that no test can prove a criterion, and takes it back
    [Tags]    case:garden/proof/person    AC-2
    A Person Decides    phone

No tool lets an agent say that no test can prove a criterion
    [Tags]    case:garden/proof/person    AC-2
    No Agent Decides

A criterion that is changed or taken out stays on the ticket, to an agent and on a Mac
    [Tags]    case:garden/proof/kept    AC-3
    What Was Changed Stays Visible    mac

A criterion that is changed or taken out stays on the ticket on an iPhone
    [Tags]    case:garden/proof/kept    AC-3
    What Was Changed Stays Visible    phone

A test that is gone since the last check is named, to an agent and on a Mac
    [Tags]    case:garden/proof/gone    AC-4
    A Test That Is Gone Is Named    mac

A test that is gone since the last check is named on an iPhone
    [Tags]    case:garden/proof/gone    AC-4
    A Test That Is Gone Is Named    phone

*** Keywords ***
Prepare
    Build Garden
    Needs The Apps
    Make A Shop To Prove    ${WORK}

Needs An Older Garden
    ${here}=    Older Garden Is Here To Compare
    Skip If    not ${here}    No Garden is installed on this machine.
