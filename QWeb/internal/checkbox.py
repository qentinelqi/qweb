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
from typing import Optional, Any, Union
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.remote.webelement import WebElement

from robot.api import logger
from QWeb.internal.exceptions import QWebInstanceDoesNotExistError, QWebElementNotFoundError
from QWeb.internal import element, text, javascript, util
from QWeb.internal.table import Table
from QWeb.internal.config_defaults import CONFIG
from QWeb.internal.input_ import is_xpath_or_css_locator

# The elements a hidden native checkbox can be clicked by: its first label, then
# its parent when that is only the drawn box (no text, and no other control in
# it). Any other element gets none.
_CLICK_SURFACES_JS = """
    var controls = 'input, button, select, textarea, a, [role="checkbox"]';
    var out = [];
    for (var i = 0; i < arguments[0].length; i++) {
        var el = arguments[0][i];
        var surfaces = [];
        var type = (el.getAttribute("type") || "").toLowerCase();
        if (el.tagName.toLowerCase() === "input" && type === "checkbox") {
            if (el.labels && el.labels.length) {
                surfaces.push(el.labels[0]);
            }
            var parent = el.parentElement;
            if (parent && parent.querySelectorAll(controls).length === 1
                    && !(parent.innerText || "").trim()) {
                surfaces.push(parent);
            }
        }
        out.push(surfaces);
    }
    return out;
"""


def _usable_with_surfaces(
    elements: list[WebElement], **kwargs: Any
) -> list[tuple[WebElement, WebElement]]:
    """The checkboxes a user can click, each with the element it is clicked by.

    A visible checkbox is clicked by itself. A styled checkbox is often a
    native input with ``display: none`` under a box that the page draws. The
    visibility filter drops that input, so the finders never returned it. It is
    kept here when its label, or a parent that is only the drawn box, passes
    the same visibility filter. That element is what it is clicked and measured
    by.

    The result starts with the visibility filter's own list in its own order.
    The hidden inputs that are kept follow it, in the order given.
    """
    if not elements:
        return []
    visible = element.get_visible_elements_from_elements(list(elements), **kwargs)
    usable = [(box, box) for box in visible]
    if not util.par2bool(kwargs.get("visibility", CONFIG["Visibility"])):
        return usable
    visible_ids = {box.id for box in visible}
    hidden = [box for box in elements if box.id not in visible_ids]
    if not hidden:
        return usable
    try:
        candidates = javascript.execute_javascript(_CLICK_SURFACES_JS, hidden) or []
    except WebDriverException as e:
        logger.debug(f"Could not read the surfaces of hidden checkboxes: {e}")
        return usable
    every_surface = [surface for surfaces in candidates for surface in surfaces or []]
    if not every_surface:
        return usable
    shown_ids = {
        surface.id
        for surface in element.get_visible_elements_from_elements(every_surface, **kwargs)
    }
    for box, surfaces in zip(hidden, candidates):
        shown = [surface for surface in surfaces or [] if surface.id in shown_ids]
        if shown:
            usable.append((box, shown[0]))
    return usable


def _box_and_click_target(
    pair: tuple[WebElement, WebElement], default: Optional[WebElement] = None
) -> tuple[WebElement, Optional[WebElement]]:
    """What a finder returns for a checkbox and the element it is clicked by.

    The second element is the one ClickCheckbox clicks when the checkbox itself
    refuses the click. For a hidden input that is its surface, else ``default``.
    """
    box, surface = pair
    return box, (default if surface.id == box.id else surface)


def is_checked(checkbox_element: WebElement) -> bool:
    """Is checkbox checked.

    Parameters
    ----------
    checkbox_element : WebElement

    Returns
    -------
    bool
    """
    js = """
        var checked = function(el) {
            if (el.hasAttribute("aria-checked")) {
                return el.attributes["aria-checked"].value;
                console.log(el.attributes["aria-checked"].value);
            }
            return el.checked;
        }
        return checked(arguments[0]);
        """
    checked = util.par2bool(javascript.execute_javascript(js, checkbox_element))
    return bool(checked)


def get_checkbox_by_locator(locator: str, anchor: str) -> tuple[WebElement, Optional[WebElement]]:
    """Get checkbox element.

    Parameters
    ----------
    locator : str
        Either text that points to the checkbox or direct xpath to the
        checkbox. If using direct XPath then add prefix xpath=.
    anchor : str
        Using if locator is not an XPath.

    Returns
    -------
    WebElement
    """
    if is_xpath_or_css_locator(locator):
        index = util.anchor_to_index(anchor)
        checkbox_element = element.get_unique_element_by_xpath(locator, index=index)
        # TODO: Check that the element is actually a checkbox
    else:  # No prefix given
        text_element = text.get_text_using_anchor(locator, anchor)
        xpath = '//input[@type="checkbox"]|//*[@role="checkbox"]'
        # Every checkbox, then the ones a user can click. A hidden input is
        # measured by its surface, because it has no box of its own.
        checkbox_elements = element.get_webelements_in_active_area(
            xpath, stay_in_current_frame=True, visibility=False
        )
        pairs = _usable_with_surfaces(checkbox_elements or [])
        closest = element.get_closest_element(text_element, [surface for _, surface in pairs])
        return _box_and_click_target(next(pair for pair in pairs if pair[1].id == closest.id))
    return checkbox_element, None


def get_checkbox_elements_from_all_documents(
    locator: str, anchor: str, index: Union[int, str], **kwargs: Any
) -> tuple[WebElement, Optional[WebElement]]:
    """Function for finding checkbox elements.
    Parameters
    ----------
    locator : str
        Label text or attribute that points to the checkbox.
    anchor : str
        in case there is duplicates.
    index : int
        If multiple matches. Use index to pick correct one.
    Returns
    -------
    WebElement
    """
    checkbox_element: Optional[WebElement]
    locator_element: Optional[WebElement]

    index = int(index) - 1
    css_selector = CONFIG["CssSelectors"]
    css = '[type="checkbox"], [role="checkbox"]'
    if not is_xpath_or_css_locator(locator) and Table.is_table_coordinates(locator):
        table = Table.ACTIVE_TABLE.update_table()
        if table is None:
            raise QWebInstanceDoesNotExistError("Table has not been defined with UseTable keyword")
        locator_element = table.get_table_cell(locator, anchor)
        checkbox_elements = element.get_element_from_childnodes(
            locator_element, css, dom_traversing=False, **kwargs
        )
        if checkbox_elements:
            return checkbox_elements[index], locator_element
        raise QWebElementNotFoundError("No matching checkbox found")
    if not css_selector or is_xpath_or_css_locator(locator):
        checkbox_element, locator_element = get_checkbox_by_locator(locator, anchor=anchor)
    else:
        checkbox_element, locator_element = get_checkbox_by_css_selector(
            locator, anchor=anchor, index=index, **kwargs
        )
        if not checkbox_element:
            checkbox_element, locator_element = get_checkbox_by_locator(locator, anchor)
    if checkbox_element:
        return checkbox_element, locator_element
    raise QWebElementNotFoundError("No matching element found")


def _checkboxes_near(locator_element: WebElement, css: str, **kwargs: Any) -> list[WebElement]:
    """The checkboxes around a text, hidden ones included: the same climb as
    element.get_element_from_childnodes, without its visibility filter."""
    limit = util.par2bool(kwargs.get("limit_traverse", CONFIG["LimitTraverse"]))
    try:
        return javascript.get_childnodes(locator_element, css, 3 if limit else 6) or []
    except WebDriverException as e:
        logger.debug(f"Could not read the checkboxes near the text: {e}")
        return []


def get_checkbox_by_css_selector(
    locator: str, anchor: str, index: int, **kwargs: Any
) -> tuple[Optional[WebElement], Optional[WebElement]]:
    """Get checkbox using css selectors."""
    checkbox_elements = []
    partial_matches: list[WebElement] = []
    css = '[type="checkbox"], [role="checkbox"]'
    if "qweb_old" not in kwargs:
        full_matches, partial_matches = element.get_elements_by_css(locator, css, **kwargs)
        if full_matches:
            pairs = _usable_with_surfaces(full_matches, **kwargs)
            if pairs:
                return _box_and_click_target(pairs[index])
    try:
        locator_element = text.get_text_using_anchor(locator, anchor, **kwargs)
        try:
            pairs = [
                (box, box)
                for box in element.get_element_from_childnodes(locator_element, css, **kwargs)
            ]
        except QWebElementNotFoundError:
            # No visible checkbox near the text: look for a hidden input there
            # whose surface is visible.
            near = _checkboxes_near(locator_element, css, **kwargs)
            pairs = [pair for pair in _usable_with_surfaces(near) if pair[1].id != pair[0].id]
            if not pairs:
                raise
        found = [box for box, _ in pairs]
        pairs += [(box, box) for box in dict.fromkeys(partial_matches) if box not in found]
        return _box_and_click_target(pairs[index], default=locator_element)
    except QWebElementNotFoundError:
        logger.trace("Element not found by visible text. Trying with partial match")
        checkbox_elements = partial_matches
    if checkbox_elements:
        logger.debug("Found element {}, index {}".format(checkbox_elements, index))
        return checkbox_elements[index], None
    return None, None
