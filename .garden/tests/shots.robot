*** Settings ***
Documentation     Garden puts a ticket's screenshots into its pull request: ticket ycwy5. GitHub is a pretended one on this machine.
Resource          steps/garden.resource
Library           steps/showing.py
Library           steps/teamwork.py
Suite Setup       Prepare
Suite Teardown    Put Github Away
Test Setup        The Shop Is As At First

*** Variables ***
${WORK}           ${ROOT}/target/showing

*** Test Cases ***
Garden writes one comment with the screenshots of each test of the newest passed run
    [Tags]    case:garden/shots/post    AC-1
    Garden Writes The Comment

Posting again changes the same comment, and newer pictures ask for it
    [Tags]    case:garden/shots/again    AC-2
    Posting Again Changes The Same Comment

A stranger's comment, the project's hooks and the checkout stay as they are
    [Tags]    case:garden/shots/again    AC-2
    Nothing Else Is Touched

A use case without a picture is named, and the gate isn't green
    [Tags]    case:garden/shots/every    AC-3
    A Use Case Without A Picture Is Named

An address that is handed in counts only as a new comment with pictures in the ticket's own pull request
    [Tags]    case:garden/shots/hand    AC-4
    Only Its Own Comment With New Pictures Counts

Pictures from before stay out of date when an older Garden writes the ticket
    [Tags]    case:garden/shots/hand    AC-4
    An Older Garden Brings No Old Pictures Back

Nothing that may be private is posted to a public repository before it is decided
    [Tags]    case:garden/shots/private    AC-5
    Nothing Private Is Posted Undecided

An address in the names of two tests is covered in both
    [Tags]    case:garden/shots/private    AC-5
    The Same Address In Two Names Is Covered In Both

In a private repository nobody has to decide
    [Tags]    case:garden/shots/private    AC-5
    A Private Repository Is Not Asked About
    Picture Of    ${TEST NAME}    shots-private-repository    A private repository    Nothing was asked, and the comment is there.

A ticket that was green before stays green
    [Tags]    case:garden/shots/before    AC-6
    What Was Green Stays Green

*** Keywords ***
Prepare
    Build Garden
    Make A Shop With A Pull Request    ${WORK}
