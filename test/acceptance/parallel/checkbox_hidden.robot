*** Settings ***
Documentation     A styled checkbox: a native input with display:none under a box that the page draws.
...               The box has no text, role or aria, so the text beside it is all a test can name.
Library           QWeb
Suite Setup       Open Browser With Default Finders
Suite Teardown    Hidden Checkbox Teardown
Test Setup        Fresh Page
Test Timeout      60 seconds

*** Variables ***
${BROWSER}    chrome

*** Test Cases ***
A row's box by the text beside it
    ClickCheckbox           ALPHA-100        on
    VerifyText              Last toggled: row1\=on
    VerifyCheckboxValue     ALPHA-100        on
    VerifyCheckboxValue     BRAVO-200        off

A box that is already on is not clicked again
    ClickCheckbox           BRAVO-200        on
    VerifyText              Last toggled: row2\=on
    ClickCheckbox           ALPHA-100        on
    VerifyText              Last toggled: row1\=on
    ClickCheckbox           BRAVO-200        on
    VerifyText              Last toggled: row1\=on
    ClickCheckbox           BRAVO-200        off
    VerifyText              Last toggled: row2\=off
    VerifyCheckboxValue     BRAVO-200        off

A row's box inside a shadow root
    SetConfig               ShadowDOM        True
    ClickCheckbox           CHARLIE-300      on
    VerifyText              Last toggled: row3\=on
    VerifyCheckboxValue     CHARLIE-300      on
    VerifyCheckboxValue     DELTA-400        off
    ClickCheckbox           Fourth item      on
    VerifyText              Last toggled: row4\=on

A row's box with CssSelectors off
    SetConfig               CssSelectors     off
    ClickCheckbox           BRAVO-200        on
    VerifyText              Last toggled: row2\=on
    VerifyCheckboxValue     BRAVO-200        on
    VerifyCheckboxValue     ALPHA-100        off

A hidden input by its visible label
    ClickCheckbox           Send me news     on
    VerifyText              Last toggled: news\=on
    VerifyCheckboxValue     Send me news     on
    ClickCheckbox           Send me news     off
    VerifyText              Last toggled: news\=off

A plain checkbox works as before
    ClickCheckbox           Remember me      on
    VerifyText              Last toggled: plain\=on
    VerifyCheckboxValue     Remember me      on

A box whose row is not shown is not found
    Run Keyword And Expect Error    QWeb*NotFoundError*
    ...                     ClickCheckbox    ZULU-900    on    timeout=2

*** Keywords ***
Open Browser With Default Finders
    # An earlier suite can leave CssSelectors off. Its value is put back at the end.
    ${before}=              SetConfig        CssSelectors    on
    Set Suite Variable      ${CSS_SELECTORS_BEFORE}          ${before}
    OpenBrowser             about:blank      ${BROWSER}      --headless

Fresh Page
    SetConfig               ShadowDOM        False
    SetConfig               CssSelectors     on
    GoTo                    ${BASE_URI}/checkbox_hidden.html
    VerifyText              Last toggled: (none)

Hidden Checkbox Teardown
    SetConfig               ShadowDOM        False
    SetConfig               CssSelectors     ${CSS_SELECTORS_BEFORE}
    CloseBrowser
