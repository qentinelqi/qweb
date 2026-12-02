// get_css_elements_synthetic.js
// CSS search for a document whose querySelectorAll is no longer the browser function.
// Lightning synthetic shadow patches it and hides component content that is physically
// in the flat tree. XPath still sees that tree; this does too.
//
// Prefers the native querySelectorAll Lightning saved on window.$nativeQuerySelectorAll$.
// A TreeWalker + element.matches walk is the fallback when that function is absent.
// Real open shadow roots are entered only when pierce is true. Faux roots
// (shadowRoot.synthetic, or a root whose nodes already sit in the host's physical tree)
// are skipped, because the flat-tree query already returned their contents.

function qwebOpenShadowRoot(el) {
    try {
        return el.shadowRoot || null;
    } catch (e) {
        return null;
    }
}

function qwebFirstElement(scope) {
    var doc = scope.nodeType === 9 ? scope : (scope.ownerDocument || document);
    try {
        var walker = doc.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT);
        return walker.nextNode();
    } catch (e) {
        return null;
    }
}

// True when probe is a physical descendant of host. TreeWalker does not enter a real
// shadow root, so this is false for native shadow content and true for synthetic shadow,
// which is flattened into the host.
function qwebIsUnderPhysicalHost(host, probe) {
    var doc = host.ownerDocument || document;
    try {
        var walker = doc.createTreeWalker(host, NodeFilter.SHOW_ELEMENT);
        while (walker.nextNode()) {
            if (walker.currentNode === probe) {
                return true;
            }
        }
    } catch (e) {
        return false;
    }
    return false;
}

function qwebIsSeparateShadow(el, sr) {
    if (!sr || sr.synthetic === true) {
        return false;
    }
    var probe = qwebFirstElement(sr);
    if (!probe) {
        return false;
    }
    return !qwebIsUnderPhysicalHost(el, probe);
}

function qwebEachElement(scope, visit) {
    var doc = scope.nodeType === 9 ? scope : (scope.ownerDocument || document);
    var walker;
    try {
        walker = doc.createTreeWalker(scope, NodeFilter.SHOW_ELEMENT);
    } catch (e) {
        return;
    }
    if (scope.nodeType === 1) {
        visit(scope);
    }
    while (walker.nextNode()) {
        visit(walker.currentNode);
    }
}

function qwebPushAll(out, seen, list) {
    for (var i = 0; i < list.length; i++) {
        if (!seen.has(list[i])) {
            seen.add(list[i]);
            out.push(list[i]);
        }
    }
}

function qwebQueryNative(node, selector, nativeAll) {
    try {
        return nativeAll.call(node, selector);
    } catch (e) {
        if (e && e.name === 'SyntaxError') {
            throw e;
        }
        // The saved function can refuse a non-Document this-value. A real shadow root
        // still has its own querySelectorAll.
        return node.querySelectorAll(selector);
    }
}

function qwebCollectRealShadows(scope, selector, nativeAll, out, seenEl, seenRoot) {
    qwebEachElement(scope, function (el) {
        var sr = qwebOpenShadowRoot(el);
        if (!sr || seenRoot.has(sr) || !qwebIsSeparateShadow(el, sr)) {
            return;
        }
        seenRoot.add(sr);
        qwebPushAll(out, seenEl, qwebQueryNative(sr, selector, nativeAll));
        qwebCollectRealShadows(sr, selector, nativeAll, out, seenEl, seenRoot);
    });
}

function qwebElementChildren(node) {
    var doc = node.nodeType === 9 ? node : (node.ownerDocument || document);
    var kids = [];
    var walker = null;
    try {
        walker = doc.createTreeWalker(node, NodeFilter.SHOW_ELEMENT);
    } catch (e) {
        walker = null;
    }
    if (walker) {
        if (walker.firstChild()) {
            do {
                kids.push(walker.currentNode);
            } while (walker.nextSibling());
        }
        return kids;
    }
    for (var c = node.firstChild; c; c = c.nextSibling) {  // qweb-dom: composed-view (shim objects only)
        if (c.nodeType === 1) {
            kids.push(c);
        }
    }
    return kids;
}

// Used only when Lightning did not keep the native querySelectorAll.
function qwebMatchesAll(root, selector, pierce) {
    document.createElement('div').matches(selector);
    var out = [];
    var seen = new Set();
    var shadowScopes = [];
    var seenRoot = new Set();
    function walk(node) {
        if (!node || seen.has(node)) {
            return;
        }
        seen.add(node);
        if (node !== root && node.nodeType === 1 && node.matches(selector)) {
            out.push(node);
        }
        if (pierce && node.nodeType === 1) {
            var sr = qwebOpenShadowRoot(node);
            if (sr && !seenRoot.has(sr) && qwebIsSeparateShadow(node, sr)) {
                seenRoot.add(sr);
                shadowScopes.push(sr);
            }
        }
        var kids = qwebElementChildren(node);
        for (var i = 0; i < kids.length; i++) {
            walk(kids[i]);
        }
    }
    walk(root);
    for (var i = 0; i < shadowScopes.length; i++) {
        walk(shadowScopes[i]);
    }
    return out;
}

function qwebCssAllPatched(root, selector, pierce) {
    root = root || document;
    var nativeAll = window.$nativeQuerySelectorAll$;
    if (typeof nativeAll !== 'function') {
        return qwebMatchesAll(root, selector, pierce);
    }
    var found;
    try {
        found = nativeAll.call(root, selector);
    } catch (e) {
        if (!e || e.name === 'SyntaxError') {
            throw e;
        }
        return qwebMatchesAll(root, selector, pierce);
    }
    var out = [];
    var seenEl = new Set();
    qwebPushAll(out, seenEl, found);
    if (pierce) {
        qwebCollectRealShadows(root, selector, nativeAll, out, seenEl, new Set());
    }
    return out;
}
