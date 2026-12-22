*** Settings ***
Documentation                   GetText with tag= and an attribute value while ShadowDOM is on.
...                             The attribute value is matched as in the light DOM (PartialMatch),
...                             and a value that is not found fails as "not found".
Library                         QWeb
Suite Setup                     OpenBrowser                 ${BASE_URI}/gettext_tag_shadow.html    ${BROWSER}    --headless
Suite Teardown                  Shadow Tag Teardown
Test Timeout                    60 seconds

*** Variables ***
${BROWSER}                      chrome

*** Test Cases ***
One of two classes, inside a shadow root
    SetConfig                   ShadowDOM                   True
    ${text}=                    GetText                     appName                     tag=h1    timeout=3
    Should Be Equal As Strings                              ${text}                     Sales

One of two classes, in the light DOM
    SetConfig                   ShadowDOM                   True
    ${text}=                    GetText                     appName                     tag=h3    timeout=3
    Should Be Equal As Strings                              ${text}                     Light

The whole attribute value, inside a shadow root
    SetConfig                   ShadowDOM                   True
    ${text}=                    GetText                     appName                     tag=h2    timeout=3
    Should Be Equal As Strings                              ${text}                     Service

One of two classes with ShadowDOM off
    SetConfig                   ShadowDOM                   False
    ${text}=                    GetText                     appName                     tag=h3    timeout=3
    Should Be Equal As Strings                              ${text}                     Light

Exact match only when the call asks for it
    SetConfig                   ShadowDOM                   True
    Run Keyword And Expect Error                            QWebElementNotFoundError*
    ...                         GetText                     appName                     tag=h1    partial_match=False    timeout=2

A value that is not on the page is reported as not found
    SetConfig                   ShadowDOM                   True
    Run Keyword And Expect Error                            QWebElementNotFoundError*
    ...                         GetText                     noSuchValue                 tag=h1    timeout=2

*** Keywords ***
Shadow Tag Teardown
    ResetConfig                 ShadowDOM
    CloseBrowser
