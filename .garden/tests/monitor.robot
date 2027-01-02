*** Settings ***
Documentation     The Monitor page: how many tickets come in and how many are merged, day by day. .garden/plans/yv4x3-monitor-page.md.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/dots.py
Library           steps/monitoring.py
Library           steps/asking.py
Suite Setup       Prepare
Suite Teardown    Put It All Away

*** Variables ***
${WORK}           ${ROOT}/target/monitor
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE_APP}      ${ROOT}/target/phone/Garden.app
${APPS_BUILT}     no

*** Test Cases ***
A Mac shows what came in and what was merged, day by day, for the time and the application that is chosen
    [Documentation]    Each number is counted a second time by the test, and VoiceOver says each day's.
    [Tags]    case:garden/monitor/days    AC-1    AC-2    AC-3    AC-5    AC-12
    Monitor Counts Like The Rows    mac
    Track Leads To Monitor    mac

An iPhone shows what came in and what was merged, day by day, for the time and the application that is chosen
    [Documentation]    Each number is counted a second time by the test, and VoiceOver says each day's.
    [Tags]    case:garden/monitor/days    AC-1    AC-2    AC-3    AC-5    AC-12
    Monitor Counts Like The Rows    phone
    Track Leads To Monitor    phone

A day is the reader's own, wherever they are
    [Tags]    case:garden/monitor/days    AC-2
    Another Zone Has Other Days

A day leads to its tickets, on a Mac and on an iPhone
    [Tags]    case:garden/monitor/day    AC-6
    A Day Leads To Its Tickets    mac
    A Day Leads To Its Tickets    phone

What nobody knows is said, on a Mac and on an iPhone, and is no zero
    [Tags]    case:garden/monitor/unknown    AC-4    AC-5
    What Isnt Known Is Said    mac
    What Isnt Known Is Said    phone

A ticket that was merged before Garden asked gets GitHub's time once
    [Tags]    case:garden/monitor/unknown    AC-4
    Everything Is As At First
    Older Merges Get Their Time

Another chart needs nothing that isn't kept already
    [Tags]    case:garden/monitor/another    AC-11
    Everything Is As At First
    A Made Up Year Has Known Answers
    Another Chart Needs Nothing New    ${WORK}/garden.db    ${WORK}/shop

Monitor shows as quickly as other pages with 5,000 tickets and a year of history, on a Mac
    [Tags]    case:garden/monitor/quick    AC-12
    Monitor Is As Quick As Other Pages    mac    10

Monitor shows as quickly as other pages with 5,000 tickets and a year of history, on an iPhone
    [Tags]    case:garden/monitor/quick    AC-12
    Monitor Is As Quick As Other Pages    phone    6

*** Keywords ***
Prepare
    Build Garden
    Needs The Apps
    Monitor Is In    mac    ${OPEN}
    Monitor Is In    phone    ${PHONE_APP}
    Make A Shop On Github    ${WORK}

Put It All Away
    Put Monitor Away
    Put Github Away
