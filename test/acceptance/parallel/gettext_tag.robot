*** Settings ***
Documentation     GetText with tag= and an attribute value that is one of three classes.
...               Passes with ShadowDOM off, fails with IndexError with ShadowDOM on.
Library           QWeb
Suite Setup       OpenBrowser    ${BASE_URI}/gettext_tag.html    chrome    --headless
Suite Teardown    CloseBrowser

*** Test Cases ***
ShadowDOM off
    SetConfig    ShadowDOM    False
    ${text}=     GetText      appName    tag=h1    timeout=3
    Should Be Equal    ${text}    Sales

ShadowDOM on
    SetConfig    ShadowDOM    True
    ${text}=     GetText      appName    tag=h1    timeout=3
    Should Be Equal    ${text}    Sales
