// find_css_branches.js
// Search for css= locators whose text filters are not a single trailing one.
//
// A branch is one alternative of a selector list:
//   {start: css, filters: [[kind, text], ...], steps: [{combinator, css, filters}, ...]}
// "start" is everything up to and including the first element that has a text filter. The
// browser resolves it as one selector, so ancestors outside the search root count
// (body.home .card) and :host() works. Each step then crosses one combinator.
//
// Runs twice for a search. The first run (allowed is null) returns every possible result.
// QWeb checks their visibility and passes the visible ones as "allowed" to the second run,
// which applies "innermost match wins". Only elements that lead to an allowed result take
// part in that, so a wrapper around the text, or a hidden copy, does not hide the element
// that has the result.
//
// Assumes these files are loaded before this one: get_recursive_walk.js,
// get_css_elements_from_shadow_dom.js, get_css_elements_synthetic.js, filter_by_text.js
// and merge_css_matches.js.

function qwebFindCssBranches(root, branches, pierce, patched, allowed) {
    var texts = new Map();
    var allowedSet = allowed ? new Set(allowed) : null;

    function textsMatch(elem, filters) {
        if (!filters.length) {
            return true;
        }
        if (!texts.has(elem)) {
            texts.set(elem, qwebVisibleText(elem));
        }
        return filters.every(function (filter) {
            return qwebTextMatches(texts.get(elem), filter[0], filter[1]);
        });
    }

    function query(scope, selector) {
        if (patched) {
            return qwebCssAllPatched(scope, selector, pierce);
        }
        if (pierce) {
            return getCssElementsFromShadowDom(scope, selector);
        }
        return Array.prototype.slice.call(scope.querySelectorAll(selector));
    }

    // With steps, the filtered element may be outside the search root (for example body
    // itself). Only the result has to be inside it.
    function startScope(branch) {
        if (!root || !branch.steps.length) {
            return root || document;
        }
        return patched ? root.ownerDocument : root.getRootNode();
    }

    function insideRoot(elem) {
        return !root || (elem !== root && (root.contains(elem) || qwebContains(root, elem)));
    }

    function findBranch(branch) {
        var last = branch.steps.length;
        var filtersAt = [branch.filters];
        var levels = [query(startScope(branch), branch.start).filter(function (elem) {
            return textsMatch(elem, branch.filters);
        })];
        var children = [];
        branch.steps.forEach(function (step, i) {
            var links = new Map();
            var found = new Set();
            levels[i].forEach(function (elem) {
                var next = qwebRelativeCss(elem, step.combinator, step.css).filter(function (item) {
                    return textsMatch(item, step.filters);
                });
                links.set(elem, next);
                next.forEach(function (item) {
                    found.add(item);
                });
            });
            filtersAt.push(step.filters);
            children.push(links);
            levels.push(Array.from(found));
        });
        var results = last ? levels[last].filter(insideRoot) : levels[0];
        if (!allowedSet) {
            return results;
        }

        // Backwards: keep the elements that lead to a result, innermost first
        var kept = results.filter(function (elem) {
            return allowedSet.has(elem);
        });
        var keptAt = [];
        for (var i = last; i >= 0; i--) {
            if (i < last) {
                kept = levels[i].filter(function (elem) {
                    return children[i].get(elem).some(function (item) {
                        return keptAt[i + 1].has(item);
                    });
                });
            }
            if (filtersAt[i].length) {
                kept = qwebInnermost(kept);
            }
            keptAt[i] = new Set(kept);
        }
        // Forwards: results that are still reachable from the kept elements
        var reached = keptAt[0];
        for (var j = 0; j < last; j++) {
            var next = new Set();
            reached.forEach(function (elem) {
                children[j].get(elem).forEach(function (item) {
                    if (keptAt[j + 1].has(item)) {
                        next.add(item);
                    }
                });
            });
            reached = next;
        }
        return Array.from(reached);
    }

    var all = [];
    branches.forEach(function (branch) {
        all = all.concat(findBranch(branch));
    });
    return qwebMergeCssMatches(all);
}
