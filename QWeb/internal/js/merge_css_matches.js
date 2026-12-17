// merge_css_matches.js
// Union of css= selector-list branches, in the same order as one querySelectorAll:
// document order in a tree, light DOM before shadow roots, and a nested shadow root
// after every match in its host's tree. An element that matches several branches
// is kept once.

function qwebHostChain(el) {
    var chain = [];
    var node = el;
    var guard = 0;
    while (node && guard++ < 100) {
        var root = node.getRootNode ? node.getRootNode() : null;
        if (!root || root.nodeType !== 11 || !root.host) {
            break;
        }
        chain.push(root.host);
        node = root.host;
    }
    chain.reverse();
    return chain;
}

function qwebCompareNodes(a, b) {
    if (a === b) {
        return 0;
    }
    var ca = qwebHostChain(a);
    var cb = qwebHostChain(b);
    var n = Math.max(ca.length, cb.length);
    var i;
    for (i = 0; i < n; i++) {
        var ha = ca[i];
        var hb = cb[i];
        if (!ha) {
            return -1;
        }
        if (!hb) {
            return 1;
        }
        if (ha === hb) {
            continue;
        }
        var pos = ha.compareDocumentPosition(hb);
        if (pos & Node.DOCUMENT_POSITION_FOLLOWING) {
            return -1;
        }
        if (pos & Node.DOCUMENT_POSITION_PRECEDING) {
            return 1;
        }
        return 0;
    }
    var sameTree = a.compareDocumentPosition(b);
    if (sameTree & Node.DOCUMENT_POSITION_FOLLOWING) {
        return -1;
    }
    if (sameTree & Node.DOCUMENT_POSITION_PRECEDING) {
        return 1;
    }
    return 0;
}

function qwebMergeCssMatches(elements) {
    var seen = new Set();
    var unique = [];
    for (var i = 0; i < elements.length; i++) {
        if (!seen.has(elements[i])) {
            seen.add(elements[i]);
            unique.push(elements[i]);
        }
    }
    unique.sort(qwebCompareNodes);
    return unique;
}

return qwebMergeCssMatches(arguments[0]);
