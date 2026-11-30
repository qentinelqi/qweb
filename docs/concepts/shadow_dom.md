# Shadow DOM Support

Modern web applications (especially those built with Web Components) often use **Shadow DOM** to encapsulate styles and markup.

## The Challenge

Elements inside a shadow root are isolated from the main document. XPath cannot see them, and a CSS selector cannot start in one tree and continue in another.

## The QWeb Solution

With Shadow DOM support enabled, Text, Item and CSS locators search the main document and every open shadow root, including nested ones. XPath does not. Turn the support on explicitly, because it changes the search scope.

### Enabling Support

Use `SetConfig` to turn on Shadow DOM traversal.

```robotframework
*** Test Cases ***
Interact with Shadow DOM
    # Enable Shadow DOM support
    SetConfig      ShadowDOM    True
    
    OpenBrowser    chrome://settings    chrome
    
    # Now QWeb can see elements inside shadow roots
    VerifyText     Clear browsing data
```

## What can search inside a shadow root

*   Text keywords, such as `ClickText` and `VerifyText`.
*   Item keywords, such as `ClickItem` and `VerifyItem`.
*   `css\=` locators, including on input keywords such as `TypeText`.
*   XPath does not find elements inside a shadow root.

```robotframework
ClickText      Save Settings
ClickElement   css\=button#save
# Does not find a button that is inside a shadow root
ClickElement   xpath\=//button[@id\='save']
```

### CSS locators

The selector has to match inside one tree: the light DOM, or a single open shadow root. It can reach nested shadow roots, but it cannot start outside a root and continue inside it. Shadow-piercing syntax such as `>>` and `>>>` is not supported, and neither are closed shadow roots, `::part()` or `::slotted()`.

Text filters work the same way as elsewhere. See [Locator Strategies](locators.md) for the selector syntax.

```robotframework
SetConfig       ShadowDOM    True
# .actions and the button are in the same shadow root
ClickElement    css\=.actions button:text-is("Save")
# settings-panel is the shadow host; .actions is inside its shadow root
ClickElement    css\=settings-panel .actions button
```

Matches in the main document come first, then matches in shadow roots in document order. `index` counts in that order.