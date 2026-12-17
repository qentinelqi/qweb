# -*- coding: utf-8 -*-
# --------------------------
# Copyright © 2014 -            Qentinel Group.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ---------------------------
from __future__ import annotations
import importlib.resources
from typing import Any, Optional, Union
from selenium.webdriver.remote.webelement import WebElement
from QWeb.internal import browser


def load_js(filename):

    # Adjust the package path as needed
    return (importlib.resources.files('QWeb.internal.js')
            .joinpath(filename)
            .read_text(encoding='utf-8'))


# Preload JS files at import
_TOAST_NOTIFICATION_JS = load_js('toast_notification.js')
_GET_VISIBILITY_JS = load_js('get_visibility.js')
_HIGHLIGHT_ELEMENT_JS = load_js('highlight_element.js')
_GET_BY_ATTRIBUTES_JS = load_js('get_by_attributes.js')
_GET_CHILDNODES_JS = load_js('get_childnodes.js')
_GET_BY_LABEL_JS = load_js('get_by_label.js')
_GET_PARENT_LIST_JS = load_js('get_parent_list.js')
_FIND_TEXT_FROM_TEXTNODES_JS = load_js('find_text_from_textnodes.js')
_GET_CLICKABLE_JS = load_js('get_clickable.js')
_GET_RECURSIVE_WALK_JS = load_js('get_recursive_walk.js')
_GET_TEXT_ELEMENTS_FROM_SHADOW_DOM_JS = load_js('get_text_elements_from_shadow_dom.js')
_GET_CLICKABLE_FROM_SHADOW_DOM_JS = load_js('get_clickable_from_shadow_dom.js')
_GET_ALL_FRAMES_FROM_SHADOW_DOM_JS = load_js('get_all_frames_from_shadow_dom.js')
_GET_ALL_INPUT_ELEMENTS_FROM_SHADOW_DOM_JS = load_js('get_all_input_elements_from_shadow_dom.js')
_GET_ALL_DROPDOWN_ELEMENTS_FROM_SHADOW_DOM_JS = load_js('get_all_dropdown_elements_shadow_dom.js')
_GET_ITEM_ELEMENTS_FROM_SHADOW_DOM_JS = load_js('get_item_elements_from_shadow_dom.js')
_FILTER_BY_TEXT_JS = load_js('filter_by_text.js')
_MERGE_CSS_MATCHES_JS = load_js('merge_css_matches.js')
_FIND_CSS_BRANCHES_JS = load_js('find_css_branches.js')
_GET_CSS_ELEMENTS_FROM_SHADOW_DOM_JS = load_js('get_css_elements_from_shadow_dom.js')
_GET_CSS_ELEMENTS_SYNTHETIC_JS = load_js('get_css_elements_synthetic.js')


def execute_javascript(script: str, *args) -> Any:
    """Run given javascript on current window.

    Parameters
    ----------
    script : str
        Javascript code.
    *args : WebElement
        WebElement object that is stored in to variable "arguments" which is
        an array in javascript. Check example.

    Returns
    -------
    str
        Output of the executed javascript.

    Example
    -------
    execute_javascript('arguments[0].setAttribute("style", "background-color:yellow")', web_element)
    """
    driver = browser.get_current_browser()
    return driver.execute_script(script, *args)


def get_visibility(web_elements: list[WebElement]) -> list[dict]:
    """Return web element objects (using external JS file, preloaded)."""
    js = _GET_VISIBILITY_JS
    return execute_javascript(js, web_elements)


def highlight_element(
    element: WebElement, draw_only: bool, flash_border: bool = False, color: str = "blue"
) -> None:
    """Highlight borders for given web element (using external JS file, preloaded)."""
    js = _HIGHLIGHT_ELEMENT_JS
    execute_javascript(js, element, draw_only, flash_border, color)


def get_by_attributes(
    elements: list[WebElement], locator: str, partial_match: bool
) -> dict[str, list[WebElement]]:
    """Return web element by its attribute value (using external JS file, preloaded)."""
    js = _GET_BY_ATTRIBUTES_JS
    return execute_javascript(js, elements, locator.replace("'", "\\'"), partial_match)


def get_css_elements_from_shadow_dom(
    selector: str, root: Optional[WebElement] = None
) -> list[WebElement]:
    """Find elements matching CSS selector under root (default: document), including
    open shadow roots. Each tree is queried separately, so selectors don't cross shadow
    boundaries (using external JS file, preloaded)."""
    js = (
        _GET_RECURSIVE_WALK_JS
        + "\n"
        + _GET_CSS_ELEMENTS_FROM_SHADOW_DOM_JS
        + "\nreturn getCssElementsFromShadowDom(...arguments);"
    )
    return execute_javascript(js, root, selector)


def query_selector_all_is_patched() -> bool:
    """True when this document's querySelectorAll is no longer the browser function.

    Lightning synthetic shadow replaces it and hides component content. A failure of
    ``toString`` itself (a lockdown script) is treated as not patched, so css= stays
    on Selenium.
    """
    js = """
        try {
            var src = Function.prototype.toString.call(Document.prototype.querySelectorAll);
            var srcEl = Function.prototype.toString.call(Element.prototype.querySelectorAll);
            return src.indexOf('[native code]') === -1
                || srcEl.indexOf('[native code]') === -1;
        } catch (e) {
            return false;
        }
    """
    return bool(execute_javascript(js))


def get_css_elements_synthetic(
    selector: str, root: Optional[WebElement] = None, pierce: bool = False
) -> list[WebElement]:
    """CSS matches on a page whose querySelectorAll is patched.

    Uses the native querySelectorAll Lightning saved, when that function exists, so
    the flat tree is visible and selector semantics stay the browser's. Otherwise
    walks with TreeWalker and ``element.matches``. ``pierce`` enters real open shadow
    roots only; faux roots are skipped because their contents are already in the flat
    tree. The selector is passed as an argument, never interpolated into the script.
    """
    js = (
        _GET_CSS_ELEMENTS_SYNTHETIC_JS
        + "\nreturn qwebCssAllPatched(arguments[0] || document, arguments[1], !!arguments[2]);"
    )
    return execute_javascript(js, root, selector, pierce)


def find_css_branches(
    root: Optional[WebElement],
    branches: list[dict[str, Any]],
    pierce: bool,
    allowed: Optional[list[WebElement]] = None,
) -> list[WebElement]:
    """Elements matching any of the parsed css= alternatives, in document order.

    See find_css_branches.js for the format of ``branches``. Without ``allowed``, returns
    every possible result. With ``allowed`` (the visible ones of those), also applies
    "innermost match wins" and returns the final results.
    """
    js = "\n".join(
        (
            _GET_RECURSIVE_WALK_JS,
            _GET_CSS_ELEMENTS_FROM_SHADOW_DOM_JS,
            _GET_CSS_ELEMENTS_SYNTHETIC_JS,
            _FILTER_BY_TEXT_JS,
            _MERGE_CSS_MATCHES_JS,
            _FIND_CSS_BRANCHES_JS,
            "return qwebFindCssBranches(...arguments);",
        )
    )
    patched = query_selector_all_is_patched()
    return execute_javascript(js, root, branches, pierce, patched, allowed)


def filter_elements_by_text(
    web_elements: list[WebElement], kind: str, text: str
) -> list[WebElement]:
    """Keep elements whose normalized innerText matches text, innermost match wins.

    kind is "has-text" (substring) or "text-is" (exact). Matching is case-sensitive.
    """
    js = _FILTER_BY_TEXT_JS + "\nreturn filterByText(...arguments);"
    return execute_javascript(js, web_elements, kind, text)


def get_css_selector_error(selector: str) -> Optional[str]:
    """Return the browser's error message if selector is not valid CSS, otherwise None.

    Uses an empty document fragment, so nothing on the page is searched.
    """
    js = (
        "try { document.createDocumentFragment().querySelector(arguments[0]); return null; }"
        " catch (e) { return (e && e.message) ? e.message : String(e); }"
    )
    return execute_javascript(js, selector)


def get_all_elements(css: str) -> list[WebElement]:
    """Return all web elements for given css-locator.
    Parameters
    ----------
    css : selector
        For example: p,h1,h2,h3,input

    Returns
    -------
    list of web elements.
    """
    return execute_javascript("return document.querySelectorAll('{}')".format(css))


def get_childnodes(
    locator_element: WebElement, css: str, level: int = 3, traverse: bool = True
) -> list[WebElement]:
    """Find matching childs for given locator element (using external JS file, preloaded)."""
    js = _GET_CHILDNODES_JS
    return execute_javascript(js, locator_element, css, level, traverse)


def get_by_label(
    locator_text: str, css: str, level: int, partial_match: bool
) -> dict[str, list[WebElement]]:
    """Find element based on its label (using external JS file, preloaded)."""
    js = _GET_BY_LABEL_JS
    return execute_javascript(js, locator_text.replace("'", "\\'"), css, level, partial_match)


def get_parent_list(
    locator_element: Union[WebElement, str], css: str
) -> Union[WebElement, list[WebElement]]:
    """Get parent list for web element (using external JS file, preloaded)."""
    js = _GET_PARENT_LIST_JS
    return execute_javascript(js, locator_element, css)


def find_text_from_textnodes(text: str, **kwargs) -> list[WebElement]:
    """Find elements whose textContent matches to preferred text
       (using external JS file, preloaded)."""
    js = _FIND_TEXT_FROM_TEXTNODES_JS
    doc = "html"
    partial = kwargs.get("partial_match")
    return execute_javascript(js, text, doc, partial)


def get_clickable(locator: str) -> list[WebElement]:
    """Find clickable elements matching the locator (using external JS file, preloaded)."""
    js = _GET_CLICKABLE_JS
    return execute_javascript(js, locator)


def get_text_elements_from_shadow_dom(locator: str, partial: bool) -> list[WebElement]:
    """Find elements in shadow DOM whose textContent matches to preferred text (using
       external JS file, preloaded)."""
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_TEXT_ELEMENTS_FROM_SHADOW_DOM_JS
    return execute_javascript(js, locator, partial)


def get_clickable_from_shadow_dom(locator: str, partial: bool) -> list[WebElement]:
    """Find clickable elements in shadow DOM matching the locator
       (using external JS file, preloaded)."""
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_CLICKABLE_FROM_SHADOW_DOM_JS
    return execute_javascript(js, locator, partial)


def get_all_frames_from_shadow_dom() -> list[WebElement]:
    """Find all iframe and frame elements in shadow DOM (using external JS file, preloaded)."""
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_ALL_FRAMES_FROM_SHADOW_DOM_JS
    return execute_javascript(js)


def get_all_input_elements_from_shadow_dom(
    input_type: Optional[str] = None,
) -> list[WebElement]:
    """Find input and textarea elements in the document tree including shadow roots.

    Parameters
    ----------
    input_type : str, optional
        When set (e.g. ``"file"``), only ``INPUT`` elements with that ``type`` are returned.
        When omitted, all ``INPUT`` and ``TEXTAREA`` elements are returned.
    """
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_ALL_INPUT_ELEMENTS_FROM_SHADOW_DOM_JS
    if input_type is not None:
        return execute_javascript(js, input_type)
    return execute_javascript(js)


def get_all_dropdown_elements_from_shadow_dom() -> list[WebElement]:
    """Find all select elements in shadow DOM (using external JS file, preloaded)."""
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_ALL_DROPDOWN_ELEMENTS_FROM_SHADOW_DOM_JS
    return execute_javascript(js)


def get_item_elements_from_shadow_dom(tag: str) -> list[WebElement]:
    """Find item elements in shadow DOM matching supported tags or a given tag
       (using external JS file, preloaded)."""
    js = _GET_RECURSIVE_WALK_JS + "\n" + _GET_ITEM_ELEMENTS_FROM_SHADOW_DOM_JS
    return execute_javascript(js, tag)


def create_toast_notification(message: str, level: str = "info", position: str = "center",
                              font_size: int = 18,
                              heading: str = "Test Automation Notification", timeout: int = 3):
    """Display toast notification in the browser via JavaScript (external file, preloaded)."""
    js = _TOAST_NOTIFICATION_JS
    js_call = (
        f"createToastNotification(\n"
        f"    {message!r},\n"
        f"    {level!r},\n"
        f"    {position!r},\n"
        f"    {font_size},\n"
        f"    {heading!r},\n"
        f"    {timeout}\n"
        f")"
    )
    full_js = js + "\n" + js_call
    return execute_javascript(full_js)
