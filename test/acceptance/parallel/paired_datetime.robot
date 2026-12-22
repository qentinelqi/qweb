*** Settings ***
Documentation    A date field paired with a time field is overwritten like a manual edit
Library          QWeb
Suite Setup      OpenBrowser    ${BASE_URI}/paired_datetime.html    ${BROWSER}    --headless
Suite Teardown   CloseAllBrowsers
Test Timeout     60 seconds

*** Variables ***
${BROWSER}    chrome

*** Test Cases ***
Typing a date keeps the paired time
    TypeText                Start Date              Jan 2, 2026
    VerifyInputValue        Start Date              Jan 2, 2026
    VerifyInputValue        Start Time              10:00 AM

Normal field is still replaced
    TypeText                Company                 Qentinel
    VerifyInputValue        Company                 Qentinel

Typing a shadow date keeps the paired time
    SetConfig               ShadowDOM               True
    TypeText                Shadow Start Date       Jan 2, 2026
    VerifyInputValue        Shadow Start Date       Jan 2, 2026
    VerifyInputValue        Shadow Start Time       10:00 AM
    [Teardown]              SetConfig               ShadowDOM               False
