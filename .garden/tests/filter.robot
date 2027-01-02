*** Settings ***
Documentation     The small box in Track that finds a ticket by its name or ID. Typed with real keys, inside the apps, so that
...               nobody's keyboard and screen are taken.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/rows.py
Library           steps/finding.py
Suite Setup       Prepare
Suite Teardown    Put Away
Test Teardown     Close It

*** Variables ***
${DB}             ${ROOT}/target/finding/garden.db
${MANY}           ${ROOT}/target/finding/many.db
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE}          ${ROOT}/target/phone/Garden.app
${ID}             com.joebad.garden
${APPS_BUILT}     no
${IPHONE}         ${False}

*** Test Cases ***
On a Mac, what is typed beside the sorts leaves the tickets that have it in their name or ID
    [Tags]    case:garden/apps/filter-mac    AC-1    AC-2    AC-3    AC-4    AC-7    AC-10
    Look For Tickets    mac    ${DB}    ${OPEN}
    Words Narrow The Tickets    240    mac

On an iPhone, what is typed beside the sorts leaves the tickets that have it in their name or ID
    [Tags]    case:garden/apps/filter-phone    AC-1    AC-2    AC-3    AC-4    AC-7
    There Is An iPhone
    Look For Tickets    iphone    ${DB}
    Words Narrow The Tickets    240    iphone

On a Mac, the box works beside the other choices, and leaves no trace when it is emptied
    [Tags]    case:garden/apps/filter-mac    AC-5    AC-6    AC-8
    Look For Tickets    mac    ${DB}    ${OPEN}
    It Works Beside The Others    mac

On an iPhone, the box works beside the other choices, and leaves no trace when it is emptied
    [Tags]    case:garden/apps/filter-phone    AC-5    AC-6    AC-8
    There Is An iPhone
    Look For Tickets    iphone    ${DB}
    It Works Beside The Others    iphone

On a Mac, a ticket and the way back leave the words and the place, and news leaves the cursor
    [Tags]    case:garden/apps/filter-mac    AC-9    AC-11
    Look For Tickets    mac    ${DB}    ${OPEN}
    The Words Stay    mac

On an iPhone, a ticket and the way back leave the words and the place, and news leaves the cursor
    [Tags]    case:garden/apps/filter-phone    AC-9    AC-11
    There Is An iPhone
    Look For Tickets    iphone    ${DB}
    The Words Stay    iphone

On a Mac, the list keeps up with typing with 1,000 tickets
    [Documentation]    From each key to the page that is drawn for it.
    [Tags]    case:garden/apps/filter-mac    AC-11
    Make A Thousand Tickets    ${MANY}
    Look For Tickets    mac    ${MANY}    ${OPEN}
    Type It    command-f
    Each Letter Shows Within    100    thing 12 of the bank
    Keep What Shows    filter-mac-thousand

On an iPhone, the list keeps up with typing with 1,000 tickets
    [Documentation]    From each letter to the page that is drawn for it.
    [Tags]    case:garden/apps/filter-phone    AC-11
    There Is An iPhone
    Make A Thousand Tickets    ${MANY}
    Look For Tickets    iphone    ${MANY}
    Each Letter Shows Within    100    thing 12 of the bank
    Keep What Shows    filter-iphone-thousand

*** Keywords ***
Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
    Make Tickets To Find    ${DB}

There Is An iPhone
    [Documentation]    One for all the tests that need it.
    IF    not $IPHONE    Start iPhone    ${PHONE}    ${ID}    ${DB}
    Set Suite Variable    ${IPHONE}    ${True}

Put Away
    Close It
    Delete iPhone

Words Narrow The Tickets
    [Documentation]    Of the errands only the first is looked for: a Mac lists those that are near what is in sight.
    [Arguments]    ${widest}    ${on}
    The Filter Is Beside The Sorts    ${widest}
    Keep What Shows    filter-${on}-before
    IF    '${on}' == 'mac'    Type It    command-f
    # A part of a word, in capitals, and of an ID: nobody presses Return.
    Type It    CARD
    Tickets Show    Pay with a card    \u00c9lan with a till    without=${{['Errand 01', 'Write a post with care']}}    says=${{['2 shown']}}
    Keep What Shows    filter-${on}-typed
    IF    '${on}' == 'mac'    It Was Said    2 tickets match
    Clear It
    Type It    ay-u
    Tickets Show    Pay with a card    without=${{['\u00c9lan with a till', 'Errand 01']}}    says=${{['1 shown']}}
    Clear It
    # Both words, in any order, one in the ID and one in the name.
    Type It    cards \u00e9lan
    Tickets Show    \u00c9lan with a till    without=${{['Pay with a card', 'Errand 01']}}
    Type It    zz
    Tickets Show    without=${{['\u00c9lan with a till', 'Errand 01', 'Write a post with care']}}    says=${{['No ticket has \u201ccards \u00e9lanzz\u201d in its name or ID.']}}
    Keep What Shows    filter-${on}-nothing
    Press It    Clear the Filter
    The Filter Holds    ${EMPTY}
    Tickets Show    Pay with a card    Errand 01    Write a post with care

It Works Beside The Others
    [Arguments]    ${on}
    # A to Z, and the blog folded.
    Press It    Name
    Press It    Blog,
    Tickets Show    Errand 01    without=${{['Write a post with care']}}
    Type It    a
    Tickets Show    Write a post with care    Errand 01    without=${{['Cards of old']}}
    # Each application has its own list, and the blog stands first. By name, with an accented letter after the plain ones.
    Type It    ${SPACE}with
    Tickets Are In This Order    Write a post with care    Pay with a card    \u00c9lan with a till
    Keep What Shows    filter-${on}-beside
    Clear It
    The Filter Holds    ${EMPTY}
    Tickets Show    Errand 01    without=${{['Write a post with care', 'Cards of old']}}
    Press It    Merged
    Type It    card
    Tickets Show    Cards of old    without=${{['Pay with a card', '\u00c9lan with a till']}}

The Words Stay
    [Arguments]    ${on}
    Type It    errand
    Tickets Show    Errand 01    without=${{['Pay with a card']}}    says=${{['30 shown']}}
    A Ticket And Back Leaves It Where It Was
    The Filter Holds    errand
    Tickets Show    without=${{['Pay with a card']}}
    Keep What Shows    filter-${on}-back
    # In the middle of a word, while an agent gives a ticket another name.
    Clear It
    Type It    eand    left    left    left
    A Ticket Changes Meanwhile    Errand 07    Meander 07
    Type It    rr
    The Filter Holds    errand
    Tickets Show    Errand 08    without=${{['Pay with a card', 'Errand 07']}}

