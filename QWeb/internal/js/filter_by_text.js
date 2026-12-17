// filter_by_text.js
// Filters elements by visible text for css= locators with :has-text() / :text-is().
// Text is innerText, trimmed, with whitespace runs collapsed (same as locator.normalize_text).
// Matching is case-sensitive. "has-text" is a substring match, "text-is" an exact match.
// Innermost match wins: an element that contains another match is dropped.
// Normally that uses element.contains(), which stops at a real shadow root.
// Lightning synthetic shadow replaces Node.contains so that nodes in different
// component owners do not contain each other. Only then is containment taken
// from the physical tree.

function qwebIsShadowRoot(node) {
    return !!node && node.nodeType === 11 && !!node.host;
}

function qwebParent(node) {
    if (!node) {
        return null;
    }
    if (qwebIsShadowRoot(node)) {
        return node.host;
    }
    var doc = node.nodeType === 9 ? null : (node.ownerDocument || document);
    if (!doc) {
        return null;
    }
    try {
        // TreeWalker.parentNode reads the physical parent, not the page's
        // patched Node.prototype.parentNode.
        var walker = doc.createTreeWalker(doc, NodeFilter.SHOW_ALL);
        walker.currentNode = node;
        var parent = walker.parentNode();
        if (parent) {
            return parent;
        }
        // A document-rooted walker stops at a real shadow root. Read it once,
        // then the next call hops to the host.
        var p = node.parentNode;
        return qwebIsShadowRoot(p) ? p : null;
    } catch (e) {
        return node.parentNode || null;
    }
}

function qwebContainsIsPatched() {
    try {
        return Function.prototype.toString.call(Node.prototype.contains)
            .indexOf('[native code]') === -1;
    } catch (e) {
        return false;
    }
}

function qwebContains(ancestor, node) {
    if (!ancestor || !node) {
        return false;
    }
    var current = node;
    var guard = 0;
    while (current && guard++ < 10000) {
        if (current === ancestor) {
            return true;
        }
        current = qwebParent(current);
    }
    return false;
}

function filterByText(elems, kind, text, keepInnermost) {
    function normalize(value) {
        return (value || "").replace(/\s+/g, " ").trim();
    }
    var matches = [];
    for (var i = 0; i < elems.length; i++) {
        var elemText = normalize(elems[i].innerText);
        var ok = kind === "text-is" ? elemText === text : elemText.indexOf(text) !== -1;
        if (ok) {
            matches.push(elems[i]);
        }
    }
    // Several filters on one element are applied together, then innermost runs once.
    if (keepInnermost === false) {
        return matches;
    }
    var physical = qwebContainsIsPatched();
    var innermost = [];
    for (var j = 0; j < matches.length; j++) {
        var containsOther = false;
        for (var k = 0; k < matches.length; k++) {
            var inside = physical ? qwebContains(matches[j], matches[k]) : matches[j].contains(matches[k]);
            if (j !== k && inside) {
                containsOther = true;
                break;
            }
        }
        if (!containsOther) {
            innermost.push(matches[j]);
        }
    }
    return innermost;
}

// Entrypoint for Selenium execute_script
return filterByText(arguments[0], arguments[1], arguments[2], arguments[3]);
