*** Settings ***
Documentation     What a test recorded, in a use case's Results: its screenshots side by side and one of them as large as the window, and
...               its video in the page, in the window and on the whole screen. Real keys, inside the apps, so that nobody's
...               keyboard or screen is taken. The window as large as the screen opens behind all others.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/rows.py
Library           steps/viewing.py
Suite Setup       Prepare
Suite Teardown    Put Away
Test Teardown     Close The Results

*** Variables ***
${OPEN}           ${ROOT}/target/open/Garden.app
${PHONE}          ${ROOT}/target/phone/Garden.app
${ID}             com.joebad.garden
${APPS_BUILT}     no

*** Test Cases ***
On a Mac, screenshots stand side by side, and one that is pressed fills the window
    [Documentation]    In the order they were taken, on as many lines as the window has room for. The arrows, two buttons and Escape work, and
    ...                the page is where it was scrolled to afterwards.
    [Tags]    case:garden/apps/viewer-mac    AC-4    AC-5    AC-6    AC-7    AC-9
    Look At Results    mac    ${OPEN}
    Pictures Stand In Lines Of    5    2    wide=1300
    Pictures Stand In Lines Of    3    3    1    wide=900
    Scroll Down A Bit
    Keep What Is Seen    viewer-mac-small
    Remember Where Picture Is    3
    Press Picture    3
    Picture Shows Large    3    mac
    Keep What Is Seen    viewer-mac-large
    Keys    right
    Picture Shows Large    4    mac
    Keep What Is Seen    viewer-mac-high
    Keys    left    left    left    left    left
    Picture Shows Large    1    mac
    Press Button    Next Picture
    Picture Shows Large    2    mac
    Press Button    Previous Picture
    Picture Shows Large    1    mac
    It Was Told    4    1    2
    Keys    escape
    Picture Is Where It Was    3
    Press Picture    7
    Keys    right
    Picture Shows Large    7    mac
    Press Button    Close
    Picture Is Where It Was    3

On a Mac, a video fills the window and the whole screen, and goes on from the same moment
    [Documentation]    Playing or paused as it was, both ways, with the buttons and with Escape.
    [Tags]    case:garden/apps/viewer-mac    AC-1    AC-2    AC-3    AC-9
    Look At Results    mac    ${OPEN}
    Start The Video
    The Video Is    in the page
    Press Button    Fill the Window, A video of \u201cIt pays\u201d
    The Video Is    in the window
    The Page Is Covered
    Keep What Is Seen    viewer-mac-video
    Press Button    Fill the Screen
    The Video Is    on the screen
    Keys    escape
    The Video Is    in the window
    Pause The Video
    Press Button    Close
    The Video Is    in the page    paused
    The Page Is Covered    no
    Press Button    Fill the Screen, A video of \u201cIt pays\u201d
    The Video Is    on the screen    paused
    Press Button    Close
    The Video Is    in the page    paused
    Keep What Is Seen    viewer-mac-back

On an iPhone, a screenshot fills the screen with the others a swipe away, and a video does too
    [Tags]    case:garden/apps/viewer-phone    AC-8    AC-9
    ${db}=    Make The Recordings
    Start iPhone    ${PHONE}    ${ID}    ${db}
    Look At Results    iphone
    Pictures Stand In Lines Of    3    3    1
    Keep What Is Seen    viewer-iphone-small
    Press Picture    3
    Picture Shows Large    3    iphone
    Keep What Is Seen    viewer-iphone-large
    Swipe To    4
    Picture Shows Large    4    iphone
    Keep What Is Seen    viewer-iphone-next
    Press Button    Close
    The Page Is Covered    no
    Press Button    Play A video of \u201cIt pays\u201d
    The Page Is Covered
    Keep What Is Seen    viewer-iphone-video

*** Keywords ***
Put Away
    Stop Looking In
    Delete iPhone
    Forget The Recordings

Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
