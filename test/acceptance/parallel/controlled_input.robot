*** Settings ***
Documentation     TypeText on a field whose component keeps its own copy of the value and updates
...               it only from input events. The script clear sent no event, so the component
...               still held the old value, drew it again on the first key, and the typed text
...               landed after it.
Library           QWeb
Suite Setup       OpenBrowser    about:blank    ${BROWSER}    --headless
Suite Teardown    CloseBrowser
Test Setup        GoTo    ${BASE_URI}/controlled_input.html
Test Timeout      60 seconds

*** Variables ***
${BROWSER}    chrome

*** Test Cases ***
A value the component holds is replaced, not appended to
    TypeText                Controlled    NewValue
    VerifyInputValue        Controlled    NewValue
    VerifyText              controlled\=[NewValue]

An empty value clears the field and the component's copy
    TypeText                Controlled    ${EMPTY}
    VerifyInputValue        Controlled    ${EMPTY}
    VerifyText              controlled\=[]

An empty field of the same component is typed into as before
    TypeText                Empty Controlled    NewValue
    VerifyInputValue        Empty Controlled    NewValue
    VerifyText              empty\=[NewValue]

A field in a shadow tree with the listener on its host is replaced
    [Setup]                 Open With Shadow DOM
    TypeText                Boxed    NewValue
    VerifyInputValue        Boxed    NewValue
    VerifyText              boxed\=[NewValue]
    [Teardown]              SetConfig    ShadowDOM    False

An editable element is replaced
    TypeText                //*[@id\="note"]    NewNote
    ${text}=                GetText    //*[@id\="note"]
    Should Be Equal         ${text}    NewNote

A plain input is replaced as before
    TypeText                Plain    new plain value
    VerifyInputValue        Plain    new plain value

The clear of a plain input is one input event before the focus
    TypeText                Plain    ab
    VerifyText              plain events: input() focus input(a) input(ab) change blur

*** Keywords ***
Open With Shadow DOM
    SetConfig               ShadowDOM    True
    GoTo                    ${BASE_URI}/controlled_input.html
