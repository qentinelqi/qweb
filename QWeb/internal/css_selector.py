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
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

from QWeb.internal import javascript
from QWeb.internal.config_defaults import CONFIG
from QWeb.internal.locator import Compound, Locator, SelectorBranch


def find_branches(
    search_root: Union[WebDriver, WebElement],
    locator: Locator,
    visible_from: Callable[..., list[WebElement]],
    **kwargs: Any,
) -> list[WebElement]:
    """Run every selector-list alternative and return the union.

    The browser first returns every possible result. Visibility is checked on those, not
    on the elements before a combinator, and it also decides the order. "Innermost match
    wins" comes last, so that only elements leading to a visible result take part in it.
    """
    root = search_root if isinstance(search_root, WebElement) else None
    pierce = bool(CONFIG["ShadowDOM"])
    branches = [to_search_steps(branch) for branch in locator.branches]
    found = javascript.find_css_branches(root, branches, pierce)
    logger.trace("CSS locator {} matched {} WebElements".format(locator.raw, len(found)))
    if not found:
        return []
    visible = visible_from(found, **kwargs)
    if not visible:
        return []
    kept = set(javascript.find_css_branches(root, branches, pierce, visible))
    logger.trace("Innermost text matches kept {} WebElements".format(len(kept)))
    return [elem for elem in visible if elem in kept]


def to_search_steps(branch: SelectorBranch) -> dict[str, Any]:
    """Convert a branch to the format of find_css_branches.js.

    Everything up to the first element with a text filter is one selector (``start``).
    """
    compounds = branch.compounds
    first = next((i for i, item in enumerate(compounds) if item.filters), len(compounds) - 1)
    start = compounds[0].css
    for combinator, compound in zip(branch.combinators[:first], compounds[1:]):
        # A hex escape at the end of an element would swallow a single space
        start += ("  " if combinator == " " else combinator) + compound.css
    return {
        "start": start,
        "filters": _filters(compounds[first]),
        "steps": [
            {"combinator": combinator, "css": compound.css, "filters": _filters(compound)}
            for combinator, compound in list(zip(branch.combinators, compounds[1:]))[first:]
        ],
    }


def _filters(compound: Compound) -> list[list[str]]:
    return [[item.kind, item.text] for item in compound.filters]
