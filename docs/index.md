# QWeb: Reliable Web Automation ![QWeb Overview](assets/logo.png){ width="75"; align="right" } 

## Why QWeb?

QWeb is text-first. Tests describe what the user sees and does. CSS selectors, XPath and image comparison are available when a more precise match is needed.

*   **Human-readable syntax:** Write tests that read like sentences.
*   **Text-first locators:** Find elements by visible text, labels, nearby anchors and attribute values such as tooltips and ARIA labels.
*   **CSS and XPath:** Use an explicit selector when text or attributes are not a unique, stable match. A well-built CSS selector can be more reliable than text.
*   **Automatic waits:** Built-in retry logic in most keywords reduces the need for explicit waits.
*   **Automatic frame handling:** Search across frames without manual frame switching.
*   **Shadow DOM support:** Text, Item and CSS locators can search open shadow roots when that support is enabled.

![QWeb Overview](assets/infograph2.png){ width="100%" }

## Philosophy

Prefer the simplest locator that uniquely and reliably identifies the intended element. Text, attributes, CSS, XPath and images are different levels of abstraction, not a ranking of reliability.

1.  **Text and attributes:** For most interactions, name the visible text or a descriptive attribute.
2.  **Explicit selectors:** Use CSS or XPath when the match depends on structure or on stable attributes.
3.  **Images:** Use image comparison when the element cannot be identified through the DOM.

## Quick Example

A login written with the visible text on the page:

```robotframework
*** Settings ***
Library    QWeb

*** Test Cases ***
User Can Log In
    Open Browser    https://example.com    chrome
    Type Text       Email       demo@example.com
    Type Text       Password    changeme
    Click Text      Sign in
    Verify Text     Dashboard
```

!!! info "AI-friendly documentation"

    QWeb documentation is also available in Markdown format for AI
    assistants, coding agents and other tools.

    - [llms.txt](llms.txt) – An index of the documentation pages.
    - [llms-full.txt](llms-full.txt) – The complete documentation in a single file.
    - [QWeb.md.txt](QWeb.md.txt) – Keyword documentation in Markdown.

    Individual pages can be copied using the **Copy as Markdown**
    button or accessed directly by replacing the `.html` extension
    in the page URL with `.md`.

## Getting Started

Ready to start automating?

*   Check the [Installation Guide](getting_started/installation.md) to set up your environment.
*   Learn about [Locator Strategies](concepts/locators.md) to write robust tests.
*   Explore [Anchors](concepts/anchors.md) for advanced spatial searches and configuration.