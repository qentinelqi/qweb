*** Settings ***
Documentation     A synchronous XMLHttpRequest has ended by the time send() returns, so the
...               request monitor must not count it. Counted after send(), it left the pending
...               count at 1 for good, and every later keyword waited out XHRTimeout.
...               The page's requests go to a data: URL, so no server is needed.
Library           QWeb
Suite Setup       OpenBrowser    about:blank    ${BROWSER}    --headless
Suite Teardown    CloseBrowser
Test Setup        Fresh Page
Test Timeout      60 seconds

*** Variables ***
${BROWSER}    chrome

*** Test Cases ***
A synchronous request leaves nothing pending and costs the next keywords nothing
    ClickText               Sync request
    Keywords After The Request Are Fast    Sync done ok

An asynchronous request is counted until it ends
    ClickText               Async request
    Keywords After The Request Are Fast    Async done ok

*** Keywords ***
Fresh Page
    SetConfig               XHRTimeout    10
    GoTo                    ${BASE_URI}/sync_xhr.html
    VerifyText              Ready

Keywords After The Request Are Fast
    [Arguments]             ${text}
    ${start}=               Evaluate    time.time()
    VerifyText              ${text}
    VerifyText              ${text}
    ${took}=                Evaluate    round(time.time() - ${start}, 2)
    Should Be True          ${took} < 3    two keywords after the request took ${took}s
    ExecuteJavascript       return window.__xhrMon ? window.__xhrMon.pending : -1    $PENDING
    Should Be Equal As Integers    ${PENDING}    0
