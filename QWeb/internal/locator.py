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
"""Parse locator strings given to *Element keywords.

Supported forms:

* ``//div``, ``(//div)[2]`` and ``xpath=//div``: XPath (default, unchanged behavior).
* ``css=div.card``: CSS selector.
* ``css=div.card:has-text("Hello")`` / ``css=div.card:text-is("Hello")``: CSS selector
  with a text filter. The filter can sit on any element, be repeated, and each
  alternative of a selector list can have its own. It can't be nested inside
  ``:has()``, ``:not()``, ``:is()`` or ``:where()``.
"""

from __future__ import annotations
from dataclasses import dataclass
from string import hexdigits
from typing import Iterator, Optional

from QWeb.internal.exceptions import QWebInvalidSelectorError

XPATH = "xpath"
CSS = "css"
HAS_TEXT = "has-text"
TEXT_IS = "text-is"

_XPATH_PREFIX = "xpath="
_CSS_PREFIX = "css="
_FILTER_TOKENS = {":has-text(": HAS_TEXT, ":text-is(": TEXT_IS}
_COMBINATORS = (">", "+", "~")


# Keywords that accept css= locators, by module
CSS_LOCATOR_KEYWORDS = {
    "QWeb.keywords.element": frozenset(
        {
            "click_element",
            "right_click",
            "hover_element",
            "is_element",
            "verify_element",
            "verify_no_element",
            "get_element_count",
            "get_webelement",
            "get_attribute",
            "verify_attribute",
            "get_coordinates",
        }
    ),
    "QWeb.keywords.text": frozenset({"get_text", "verify_element_text"}),
    # these share the input field lookup (internal input_.get_input_elements_from_all_documents)
    "QWeb.keywords.input_": frozenset(
        {
            "type_text",
            "type_secret",
            "verify_input_value",
            "verify_input_status",
            "verify_input_element",
            "get_input_value",
            "upload_file",
            "press_key",
        }
    ),
}
# kwargs that would turn the locator into an attribute search; ignored with css=
IGNORED_WITH_CSS = ("selector", "tag")


@dataclass(frozen=True)
class TextFilter:
    """Text filter parsed from ``:has-text("...")`` or ``:text-is("...")``.

    ``text`` is normalized: trimmed, with whitespace runs collapsed to one space.
    """

    kind: str
    text: str


@dataclass(frozen=True)
class Compound:
    """One element of a CSS selector, with any text filters of that element removed.

    ``css`` is valid CSS for the browser. It is ``*`` when the compound was only a filter,
    as in ``div > :has-text("Hi")``.
    """

    css: str
    filters: tuple[TextFilter, ...]


@dataclass(frozen=True)
class SelectorBranch:
    """One alternative of a selector list, split at combinators.

    ``combinators[i]`` sits between ``compounds[i]`` and ``compounds[i + 1]``.
    A space means the descendant combinator. ``>``, ``+`` and ``~`` are the others.
    """

    compounds: tuple[Compound, ...]
    combinators: tuple[str, ...]


@dataclass(frozen=True)
class Locator:
    """Parsed locator.

    ``strategy`` is ``"xpath"`` or ``"css"``. ``value`` is the XPath expression or, for a
    single trailing text filter, the CSS selector without that filter. ``raw`` is the
    original string, used in error messages. ``branches`` is set when filters are not a
    single trailing one: a selector list, several filters, or a filter before a combinator.
    """

    strategy: str
    value: str
    raw: str
    text_filter: Optional[TextFilter] = None
    branches: tuple[SelectorBranch, ...] = ()

    @property
    def is_css(self) -> bool:
        return self.strategy == CSS

    def selectors_for_validation(self) -> tuple[str, ...]:
        """CSS strings the browser should syntax-check before the search starts."""
        if not self.branches:
            return (self.value,)
        return tuple(compound.css for branch in self.branches for compound in branch.compounds)


def is_css_locator(locator: object) -> bool:
    """Return True if locator is a string starting with the ``css=`` prefix."""
    return isinstance(locator, str) and locator.lstrip().startswith(_CSS_PREFIX)


def normalize_text(text: str) -> str:
    """Trim text and collapse whitespace runs to a single space."""
    return " ".join(text.split())


def parse_locator(locator: str) -> Locator:
    """Parse locator string into strategy, value and optional text filter.

    XPath locators are returned as today: ``xpath=`` prefix is removed, anything
    else without the ``css=`` prefix is XPath as is.

    Raises
    ------
    QWebInvalidSelectorError
        If a ``css=`` locator has invalid syntax that can be detected without a
        browser (empty selector, misplaced or malformed text filter).
    """
    if is_css_locator(locator):
        selector = locator.strip().split("=", 1)[1].strip()
        return _parse_css(selector, locator)
    if locator.startswith(_XPATH_PREFIX):
        return Locator(XPATH, locator.split("=", 1)[1], locator)
    return Locator(XPATH, locator, locator)


def _invalid(raw: str, reason: str) -> QWebInvalidSelectorError:
    return QWebInvalidSelectorError(f"Invalid CSS selector in locator '{raw}': {reason}")


_DEPTH_CHANGE = {"(": 1, "[": 1, ")": -1, "]": -1}


def _filter_kind_at(selector: str, pos: int) -> Optional[str]:
    """Return the filter kind if a :has-text( / :text-is( token starts at pos."""
    for token, kind in _FILTER_TOKENS.items():
        if selector.startswith(token, pos):
            return kind
    return None


def _after_escape(selector: str, pos: int) -> int:
    """Return the index after the CSS escape that starts with the backslash at pos.

    A hex escape has one to six digits and can end with one whitespace character that
    belongs to the escape: ``#\\31 23`` is the id ``123``, not two elements.
    """
    end = pos + 1
    while end < len(selector) and end - pos <= 6 and selector[end] in hexdigits:
        end += 1
    if end == pos + 1:
        return pos + 2  # escaped character, e.g. \" or \:
    if end < len(selector) and selector[end].isspace():
        end += 1
    return end


def _iter_syntax(selector: str) -> Iterator[tuple[int, str, int]]:
    """Yield (index, character, nesting depth) for characters that are CSS syntax.

    Contents of quoted strings and escapes are skipped. The opening quote and the
    backslash of an escape are yielded, because they are part of the element's selector.
    """
    depth = 0
    quote: Optional[str] = None
    i = 0
    while i < len(selector):
        char = selector[i]
        if not quote:
            yield i, char, depth
        if char == "\\":
            i = i + 2 if quote else _after_escape(selector, i)
            continue
        if quote:
            quote = None if char == quote else quote
        elif char in ("'", '"'):
            quote = char
        else:
            depth += _DEPTH_CHANGE.get(char, 0)
        i += 1


def _scan_selector(selector: str) -> tuple[list[tuple[int, str, int]], bool]:
    """Find text filter tokens outside quotes and CSS escapes.

    Returns a list of (start index, kind, nesting depth) and whether the selector has
    a top-level comma (selector list).
    """
    filters: list[tuple[int, str, int]] = []
    has_top_level_comma = False
    for i, char, depth in _iter_syntax(selector):
        kind = _filter_kind_at(selector, i)
        if kind:
            filters.append((i, kind, depth))
        has_top_level_comma = has_top_level_comma or (char == "," and depth == 0)
    return filters, has_top_level_comma


def _filter_base(base: str, raw: str, token: str) -> str:
    """Return the selector part before the text filter, ready for querySelectorAll."""
    if not base.strip():
        raise _invalid(raw, f'{token}) needs a selector before it, e.g. css=*{token}"text")')
    last, char, _depth = list(_iter_syntax(base))[-1]
    if last == len(base) - 1 and (char.isspace() or char in _COMBINATORS):
        # "div :has-text(...)" means any descendant of div, like "div *"
        base = base + "*"
    return base.strip()


def _parse_css(selector: str, raw: str) -> Locator:
    if not selector:
        raise _invalid(raw, "selector is empty")

    filters, has_top_level_comma = _scan_selector(selector)
    if not filters:
        return Locator(CSS, selector, raw)
    # One filter at the end, not in a list: keep the original single-query result.
    if len(filters) == 1 and filters[0][2] == 0 and not has_top_level_comma:
        start, kind, _depth = filters[0]
        token = f":{kind}("
        text, end = _read_filter_argument(selector, start + len(token), raw, token)
        if not selector[end:].strip():
            base = _filter_base(selector[:start], raw, token)
            normalized = normalize_text(text)
            if not normalized:
                raise _invalid(raw, f"{token}) text is empty")
            return Locator(CSS, base, raw, TextFilter(kind, normalized))
    return _parse_extended_css(selector, raw)


def _split_selector_list(selector: str, raw: str) -> list[str]:
    """Split on commas at depth 0, outside quotes."""
    parts: list[str] = []
    start = 0
    for i, char, depth in _iter_syntax(selector):
        if char == "," and depth == 0:
            parts.append(selector[start:i].strip())
            start = i + 1
    parts.append(selector[start:].strip())
    if any(not part for part in parts):
        raise _invalid(raw, "selector list has an empty selector")
    return parts


def _split_complex(selector: str, raw: str) -> tuple[list[str], list[str]]:
    """Split one alternative into compounds and the combinators between them."""
    compounds: list[str] = []
    combinators: list[str] = []
    start = 0
    gap: Optional[int] = None  # where the whitespace / combinator after a compound starts
    combinator = " "
    for i, char, depth in _iter_syntax(selector):
        if depth == 0 and (char.isspace() or char in _COMBINATORS):
            if gap is None:
                gap = i
            if char in _COMBINATORS:
                if combinator != " ":
                    raise _invalid(raw, "selector is missing an element")
                combinator = char
        elif gap is not None:
            compounds.append(selector[start:gap])
            combinators.append(combinator)
            start, gap, combinator = i, None, " "
    if combinator != " ":
        raise _invalid(raw, "selector is missing an element")
    compounds.append(selector[start:])
    return compounds, combinators


def _compound_from_text(compound: str, raw: str) -> Compound:
    """Remove depth-0 text filters from one compound. Reject filters nested in functions."""
    if not compound:
        raise _invalid(raw, "selector is missing an element")
    filters: list[TextFilter] = []
    kept: list[str] = []
    end = 0
    for i, _char, depth in _iter_syntax(compound):
        kind = _filter_kind_at(compound, i)
        if not kind:
            continue
        token = f":{kind}("
        if depth != 0:
            raise _invalid(
                raw,
                f"{token}) can't be used inside another pseudo-class "
                "such as :has(), :not(), :is() or :where()",
            )
        kept.append(compound[end:i])
        text, end = _read_filter_argument(compound, i + len(token), raw, token)
        # Only another :pseudo, .class, #id or [attribute] can continue the same element
        if end < len(compound) and compound[end] not in ":.#[":
            rest = compound[end:]
            raise _invalid(raw, f"{token}) needs a space or a combinator before '{rest}'")
        normalized = normalize_text(text)
        if not normalized:
            raise _invalid(raw, f"{token}) text is empty")
        filters.append(TextFilter(kind, normalized))
    kept.append(compound[end:])
    return Compound("".join(kept) or "*", tuple(filters))


def _parse_branch(selector: str, raw: str) -> SelectorBranch:
    texts, combinators = _split_complex(selector, raw)
    compounds = tuple(_compound_from_text(text, raw) for text in texts)
    return SelectorBranch(compounds, tuple(combinators))


def _parse_extended_css(selector: str, raw: str) -> Locator:
    branches = tuple(_parse_branch(part, raw) for part in _split_selector_list(selector, raw))
    return Locator(CSS, selector, raw, branches=branches)


def _read_filter_argument(selector: str, pos: int, raw: str, token: str) -> tuple[str, int]:
    """Read quoted filter argument starting at pos.

    Returns the unescaped text and the index right after the closing parenthesis.
    """
    while pos < len(selector) and selector[pos].isspace():
        pos += 1
    if pos >= len(selector) or selector[pos] not in ("'", '"'):
        raise _invalid(raw, f"{token}) text must be in quotes")
    quote = selector[pos]
    pos += 1
    chars: list[str] = []
    while pos < len(selector):
        char = selector[pos]
        if char == "\\" and pos + 1 < len(selector):
            chars.append(selector[pos + 1])
            pos += 2
            continue
        if char == quote:
            break
        chars.append(char)
        pos += 1
    else:
        raise _invalid(raw, f"{token}) text has no closing quote")
    pos += 1  # closing quote
    while pos < len(selector) and selector[pos].isspace():
        pos += 1
    if pos >= len(selector) or selector[pos] != ")":
        raise _invalid(raw, f"{token}) is missing the closing parenthesis")
    return "".join(chars), pos + 1
