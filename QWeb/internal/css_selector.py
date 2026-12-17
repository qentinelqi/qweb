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
"""Search for css= locators whose text filters are not a single trailing one."""

from __future__ import annotations
from typing import Any, Callable, Union

from robot.api import logger
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

from QWeb.internal import javascript
from QWeb.internal.config_defaults import CONFIG
from QWeb.internal.locator import Locator, SelectorBranch, TextFilter

_SearchRoot = Union[WebDriver, WebElement]
_Visible = Callable[..., list[WebElement]]


def find_branches(
    search_root: _SearchRoot, locator: Locator, visible_from: _Visible, **kwargs: Any
) -> list[WebElement]:
    """Run every selector-list alternative and return the union.

    A filter on the last element of an alternative is one browser query.
    A filter on an earlier element is resolved first, then the next combinator
    is applied from those elements. Visibility is checked on the final elements.
    """
    pierce = bool(CONFIG["ShadowDOM"])
    groups: list[list[WebElement]] = []
    for branch in locator.branches:
        if any(compound.filters for compound in branch.compounds[:-1]):
            found = _by_steps(search_root, branch, pierce, visible_from, **kwargs)
        else:
            found = _by_one_query(search_root, branch, pierce, visible_from, **kwargs)
        groups.append(found)
    if len(groups) == 1:
        return groups[0]
    flat = [item for group in groups for item in group]
    if not flat:
        return []
    return javascript.merge_css_matches(flat)


def _by_one_query(
    search_root: _SearchRoot,
    branch: SelectorBranch,
    pierce: bool,
    visible_from: _Visible,
    **kwargs: Any,
) -> list[WebElement]:
    selector = _join_branch(branch)
    elements = _query(search_root, selector, pierce)
    logger.trace("CSS selector {} matched {} WebElements".format(selector, len(elements)))
    elements = visible_from(elements, **kwargs)
    return _apply_filters(elements, branch.compounds[-1].filters)


def _by_steps(
    search_root: _SearchRoot,
    branch: SelectorBranch,
    pierce: bool,
    visible_from: _Visible,
    **kwargs: Any,
) -> list[WebElement]:
    first = branch.compounds[0]
    elements = _query(search_root, first.css, pierce)
    elements = _apply_filters(elements, first.filters)
    rest = branch.compounds[1:]
    for index, compound in enumerate(rest):
        nxt: list[WebElement] = []
        for current in elements:
            found = javascript.get_css_elements_relative(
                current, branch.combinators[index], compound.css
            )
            for item in found:
                if item not in nxt:
                    nxt.append(item)
        # Visibility belongs to the element the keyword returns, not to parents.
        if index == len(rest) - 1:
            nxt = visible_from(nxt, **kwargs)
        elements = _apply_filters(nxt, compound.filters)
    return elements


def _query(search_root: _SearchRoot, selector: str, pierce: bool) -> list[WebElement]:
    if javascript.query_selector_all_is_patched():
        root = search_root if isinstance(search_root, WebElement) else None
        return javascript.get_css_elements_synthetic(selector, root, pierce)
    if pierce:
        root = search_root if isinstance(search_root, WebElement) else None
        return javascript.get_css_elements_from_shadow_dom(selector, root)
    return search_root.find_elements(By.CSS_SELECTOR, selector)


def _join_branch(branch: SelectorBranch) -> str:
    parts = [branch.compounds[0].css]
    for combinator, compound in zip(branch.combinators, branch.compounds[1:]):
        parts.append(" " if combinator == " " else combinator)
        parts.append(compound.css)
    return "".join(parts)


def _apply_filters(elements: list[WebElement], filters: tuple[TextFilter, ...]) -> list[WebElement]:
    if not elements or not filters:
        return elements
    last = len(filters) - 1
    for index, text_filter in enumerate(filters):
        elements = javascript.filter_elements_by_text(
            elements, text_filter.kind, text_filter.text, innermost=index == last
        )
        if not elements:
            return []
    return elements
