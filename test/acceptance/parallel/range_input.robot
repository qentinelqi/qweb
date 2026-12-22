*** Settings ***
Documentation     TypeText on an input of type range. A slider has no text: the script clear set it
...               to the middle of its range and the digit keys did nothing, so the keyword passed
...               and the slider stayed where the clear had put it.
Library           QWeb
Suite Setup       OpenBrowser    about:blank    ${BROWSER}    --headless
Suite Teardown    CloseBrowser
Test Setup        GoTo    ${BASE_URI}/range_input.html
Test Timeout      60 seconds

*** Variables ***
${BROWSER}    chrome

*** Test Cases ***
A slider takes the typed number
    TypeText                Volume    40
    VerifyInputValue        Volume    40

The page hears the value as input and as change
    TypeText                Volume    40
    VerifyText              heard: volume\=[40]
    VerifyText              committed: volume\=[40]

A value typed a second time replaces the first
    TypeText                Volume    40
    TypeText                Volume    75
    VerifyInputValue        Volume    75
    VerifyText              committed: volume\=[75]

A value above the maximum stops at the maximum
    TypeText                Volume    150
    VerifyInputValue        Volume    100

A value between two steps goes to a step
    TypeText                Rating    37
    VerifyInputValue        Rating    40

A text that is not a number is refused
    Run Keyword And Expect Error    QWebValueError: A range input takes a number, got 'loud'
    ...                     TypeText    Volume    loud
    VerifyInputValue        Volume    20

A slider in a shadow tree takes the typed number
    [Setup]                 Open With Shadow DOM
    TypeText                Depth    40
    VerifyInputValue        Depth    40
    VerifyText              committed: depth\=[40]
    [Teardown]              SetConfig    ShadowDOM    False

A text input on the same page is typed as before
    TypeText                Name    new name
    VerifyInputValue        Name    new name

*** Keywords ***
Open With Shadow DOM
    SetConfig               ShadowDOM    True
    GoTo                    ${BASE_URI}/range_input.html
