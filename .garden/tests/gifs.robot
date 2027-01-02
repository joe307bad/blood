*** Settings ***
Documentation     GIFs of the parts of a test's video that matter: an agent has them cut out with `make_gif`, from a real run of a small
...               window, and people see them play in the use case's Results. Nothing takes the screen or the keyboard.
Resource          steps/garden.resource
Library           steps/screen.py
Library           steps/rows.py
Library           steps/gifs.py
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
An agent cuts GIFs out of a test's video, by its steps or by seconds
    [Documentation]    Garden says when each step was, so nobody has to watch the video. The light is off, then green, then red: each GIF
    ...                shows its part and no other, the words in it can be read, and the video stays as it is. They belong to that run.
    [Tags]    case:garden/evidence/gifs    AC-1    AC-2    AC-3    AC-5    AC-6    AC-7    AC-8
    A Run Is Recorded
    The Agent Is Told When Each Step Was
    ${green}=    A Gif Of    The light turns green    first_step=3    last_step=4
    It Shows    ${green}    off    green
    Its Words Can Be Read    ${green}    green
    # Another try at the same moment takes the place of the one before.
    A Gif Of    It is dark    from=0.1    to=1.5
    ${off}=    A Gif Of    The light is off at first    from=0.2    to=1.7
    It Shows    ${off}    off
    The Last Run Has Gifs    The light is off at first    The light turns green
    Is Refused    the video is    from=1    to=99    says=Too far
    Is Refused    the video is    from=4    to=2    says=Backwards
    Is Refused    1 to 7    first_step=9    says=No such step
    Is Refused    not by both    first_step=1    from=1    says=Both
    Is Refused    one line that says    first_step=3
    Is Refused    has no video    from=0    to=1    says=Nothing    test=Nothing is seen
    Is Refused    there is no such test    from=0    to=1    says=Nothing    test=Something else
    Agents Are Told When To Make One
    # Its GIFs stay with it, and aren't a newer run's.
    A Ticket Is About This Run
    A Run Is Recorded
    The Last Run Has Gifs
    The Run Before Has Gifs    The light is off at first    The light turns green

On a Mac, a test's GIFs play under its video, each with its line of text
    [Documentation]    Each has a button to pause it. For who asked for less motion they stand still until Play is pressed.
    [Tags]    case:garden/apps/gifs-mac    AC-4    AC-9
    Look At Gifs    mac    ${OPEN}
    Each Gif Says What It Shows
    Gif Moves    1
    Keep What Is Seen    gifs-mac
    Press Gif    Pause    1
    Gif Stands Still    1
    Press Gif    Play    1
    Gif Moves    1
    Look At Gifs    mac    ${OPEN}    motion=less
    Each Gif Says What It Shows
    Gif Stands Still    1
    Press Gif    Play    1
    Gif Moves    1

On an iPhone, a test's GIFs play under its video, each with its line of text
    [Documentation]    As on a Mac.
    [Tags]    case:garden/apps/gifs-phone    AC-4    AC-9
    ${db}=    Make The Recordings
    Start iPhone    ${PHONE}    ${ID}    ${db}
    Look At Gifs    iphone
    Each Gif Says What It Shows
    Gif Moves    1
    Keep What Is Seen    gifs-iphone
    Press Gif    Pause    1
    Gif Stands Still    1
    Press Gif    Play    1
    Gif Moves    1
    Look At Gifs    iphone    motion=less
    Each Gif Says What It Shows
    Gif Stands Still    1
    Press Gif    Play    1
    Gif Moves    1

*** Keywords ***
Put Away
    Stop Looking In
    Delete iPhone
    Forget The Recordings
    Forget The Run

Prepare
    Needs A Mac
    Stay Behind
    Build Garden
    IF    $APPS_BUILT != 'True'    In The Checkout    sh    ${STEPS}/apps.sh
