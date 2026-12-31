*** Settings ***
Documentation     All of Garden's tests. They share one simulated iPhone: see steps/iphone.py.
Library           OperatingSystem
Library           Process
Suite Setup       Share One Iphone
Suite Teardown    Run Process    python3    ${CURDIR}/steps/iphone.py    end

*** Keywords ***
Share One Iphone
    ${file}=    Normalize Path    ${OUTPUT DIR}/iphone.id
    Remove File    ${file}
    Set Environment Variable    GARDEN_TEST_IPHONE    ${file}
