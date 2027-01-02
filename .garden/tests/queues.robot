*** Settings ***
Documentation     One queue for a whole machine, ticket he473-shared-queue. Agents with two applications ask for
...               their turns in real sessions, and people see one line for the machine in both apps.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/queueing.py
Library           steps/teamwork.py
Suite Setup       Prepare
Suite Teardown    Run Keywords    The Agents Go    AND    Put Devices Away

*** Variables ***
${WORK}           ${ROOT}/target/queues
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE_APP}      ${ROOT}/target/phone/Garden.app

*** Test Cases ***
Turns start in the order they were asked for, whichever the application
    [Tags]    case:garden/queue/machine    AC-1    AC-4
    Scene    queue    Turns start in the order they were asked for, whichever the application

A full run of one application lets a ticket of another in, and nobody else
    [Tags]    case:garden/queue/full    AC-1
    Scene    full    A full run of one application lets a ticket of another in, and nobody else

A strong machine tests several applications at once, and never two versions of one
    [Tags]    case:garden/queue/several    AC-2
    Scene    several    A strong machine tests several applications at once, and never two versions of one

Tests that measure time have the machine to themselves
    [Tags]    case:garden/queue/alone    AC-3
    Scene    alone    Tests that measure time have the machine to themselves

A turn that another application took over runs no more tests, and its agent is told
    [Tags]    case:garden/queue/passes    AC-4    AC-5
    Scene    passes    A turn that another application took over runs no more tests, and its agent is told

A heavy build takes a place in the same line
    [Tags]    case:garden/queue/builds    AC-7
    Scene    builds    A heavy build takes a place in the same line

Sessions of an older Garden go on working beside a new one
    [Tags]    case:garden/queue/older    AC-8
    ${older}=    An Older Garden
    Skip If    $older == ''    No Garden from before the shared queue is here to try with. Set GARDEN_OLDER to one.
    Set Environment Variable    GARDEN_OLDER    ${older}
    ${said}=    Scene    older    Sessions of an older Garden go on working beside a new one
    Should Contain    ${said}    The older one started beside it

What is written about turns says how they work now
    [Tags]    case:garden/queue/written    AC-8
    ${said}=    What Is Written About Turns    ${ROOT}
    Picture Of    What is written about turns says how they work now    queue-written    The readme, the site and the tool    ${said}

On a Mac, a machine has one line for all its applications
    [Tags]    case:garden/queue/shown    AC-6
    One Line Shows    mac    queues-mac    1 agent testing, 2 waiting

On an iPhone, a machine has one line for all its applications
    [Tags]    case:garden/queue/shown    AC-6
    One Line Shows    phone    queues-phone    1 agent testing, 2 waiting

A build shows in the line of its machine, in both apps
    [Tags]    case:garden/queue/shown    AC-6    AC-7
    One Line Shows    mac    queues-mac-build    0 agents testing, 1 building, 1 waiting    build=yes
    One Line Shows    phone    queues-phone-build    0 agents testing, 1 building, 1 waiting    build=yes

*** Keywords ***
Prepare
    Build Garden
    Needs A Mac
    Stay Behind
    IF    not $APPS_BUILT    In The Checkout    sh    ${STEPS}/apps.sh
    Make Two Shops    ${WORK}

Scene
    [Arguments]    ${scene}    ${name}
    ${said}=    Check    check.sh    ${scene}
    Picture Of    ${name}    queue-${scene}    What each agent was told    ${said}
    RETURN    ${said}
