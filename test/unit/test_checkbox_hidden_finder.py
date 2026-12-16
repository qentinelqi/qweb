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
"""The checkbox finders and a hidden native input under a box that the page draws.

The visibility filter drops an input with ``display: none``. The finders keep it
when its label, or a parent that is only the drawn box, passes that filter, and
return that element as the one ClickCheckbox clicks.
"""

from unittest.mock import MagicMock, patch

from selenium.common.exceptions import WebDriverException

from QWeb.internal import checkbox
from QWeb.internal.exceptions import QWebElementNotFoundError


def _el(name):
    el = MagicMock(name=name)
    el.id = name
    return el


def _filter(*shown):
    """The visibility filter: keeps the given elements, in the order it is asked."""
    names = {el.id for el in shown}
    return lambda elements, **kwargs: [el for el in elements if el.id in names]


def _usable(elements, shown, surfaces, **kwargs):
    with patch.object(
        checkbox.element, "get_visible_elements_from_elements", side_effect=_filter(*shown)
    ), patch.object(checkbox.javascript, "execute_javascript", return_value=surfaces) as script:
        return checkbox._usable_with_surfaces(elements, **kwargs), script


def test_no_candidates_give_nothing():
    assert checkbox._usable_with_surfaces([]) == []


def test_visible_checkboxes_are_the_filters_list_and_no_script_runs():
    a, b = _el("a"), _el("b")
    usable, script = _usable([a, b], shown=[a, b], surfaces=None)
    assert usable == [(a, a), (b, b)]
    script.assert_not_called()


def test_a_hidden_input_with_a_shown_label_follows_the_visible_ones():
    hidden, visible, label = _el("hidden"), _el("visible"), _el("label")
    usable, _ = _usable([hidden, visible], shown=[visible, label], surfaces=[[label]])
    assert usable == [(visible, visible), (hidden, label)]


def test_the_first_shown_surface_is_taken():
    hidden, label, parent = _el("hidden"), _el("label"), _el("parent")
    usable, _ = _usable([hidden], shown=[parent], surfaces=[[label, parent]])
    assert usable == [(hidden, parent)]
    usable, _ = _usable([hidden], shown=[label, parent], surfaces=[[label, parent]])
    assert usable == [(hidden, label)]


def test_a_hidden_input_without_a_shown_surface_is_dropped():
    hidden, visible, parent = _el("hidden"), _el("visible"), _el("parent")
    usable, _ = _usable([hidden, visible], shown=[visible], surfaces=[[parent]])
    assert usable == [(visible, visible)]
    usable, _ = _usable([hidden, visible], shown=[visible], surfaces=[[]])
    assert usable == [(visible, visible)]


def test_with_visibility_off_the_filter_decides_alone():
    a, b = _el("a"), _el("b")
    usable, script = _usable([a, b], shown=[a, b], surfaces=None, visibility=False)
    assert usable == [(a, a), (b, b)]
    script.assert_not_called()


def test_a_failed_surface_script_leaves_the_filters_list():
    hidden, visible = _el("hidden"), _el("visible")
    with patch.object(
        checkbox.element, "get_visible_elements_from_elements", side_effect=_filter(visible)
    ), patch.object(
        checkbox.javascript, "execute_javascript", side_effect=WebDriverException("stale")
    ):
        assert checkbox._usable_with_surfaces([hidden, visible]) == [(visible, visible)]


def test_click_target_is_the_surface_of_a_hidden_input_only():
    box, surface, text = _el("box"), _el("surface"), _el("text")
    assert checkbox._box_and_click_target((box, box)) == (box, None)
    assert checkbox._box_and_click_target((box, box), default=text) == (box, text)
    assert checkbox._box_and_click_target((box, surface), default=text) == (box, surface)


def _by_css(near_visible, near_all, surfaces, shown):
    """get_checkbox_by_css_selector with a text that is found and no attribute match."""
    text = _el("text")
    climb = MagicMock(return_value=near_visible)
    if not near_visible:
        climb.side_effect = QWebElementNotFoundError("Child with tag not found.")
    with patch.object(checkbox.element, "get_elements_by_css", return_value=([], [])), patch.object(
        checkbox.text, "get_text_using_anchor", return_value=text
    ), patch.object(checkbox.element, "get_element_from_childnodes", climb), patch.object(
        checkbox.javascript, "get_childnodes", return_value=near_all
    ) as unfiltered, patch.object(
        checkbox.element, "get_visible_elements_from_elements", side_effect=_filter(*shown)
    ), patch.object(
        checkbox.javascript, "execute_javascript", return_value=surfaces
    ):
        return checkbox.get_checkbox_by_css_selector("Row text", "1", 0), text, unfiltered


def test_a_visible_checkbox_near_the_text_is_found_as_before():
    box = _el("box")
    found, text, unfiltered = _by_css([box], near_all=[box], surfaces=None, shown=[box])
    assert found == (box, text)
    unfiltered.assert_not_called()


def test_a_hidden_input_near_the_text_is_found_with_its_surface():
    hidden, parent = _el("hidden"), _el("parent")
    found, _, _ = _by_css([], near_all=[hidden], surfaces=[[parent]], shown=[parent])
    assert found == (hidden, parent)


def test_a_hidden_input_without_a_surface_is_not_found_near_the_text():
    hidden = _el("hidden")
    found, _, _ = _by_css([], near_all=[hidden], surfaces=[[]], shown=[])
    assert found == (None, None)


def test_a_partial_match_that_is_already_found_is_not_listed_twice():
    box, other, text = _el("box"), _el("other"), _el("text")
    with patch.object(
        checkbox.element, "get_elements_by_css", return_value=([], [box, other])
    ), patch.object(checkbox.text, "get_text_using_anchor", return_value=text), patch.object(
        checkbox.element, "get_element_from_childnodes", return_value=[box]
    ):
        assert checkbox.get_checkbox_by_css_selector("Row", "1", 0) == (box, text)
        assert checkbox.get_checkbox_by_css_selector("Row", "1", 1) == (other, text)


def test_an_attribute_match_on_a_hidden_input_returns_its_surface():
    hidden, label = _el("hidden"), _el("label")
    with patch.object(
        checkbox.element, "get_elements_by_css", return_value=([hidden], [])
    ), patch.object(
        checkbox.element, "get_visible_elements_from_elements", side_effect=_filter(label)
    ), patch.object(checkbox.javascript, "execute_javascript", return_value=[[label]]):
        assert checkbox.get_checkbox_by_css_selector("Send me news", "1", 0) == (hidden, label)


def test_the_nearest_checkbox_to_a_text_can_be_a_hidden_input():
    text, visible, hidden, parent = _el("text"), _el("visible"), _el("hidden"), _el("parent")
    with patch.object(checkbox.text, "get_text_using_anchor", return_value=text), patch.object(
        checkbox.element, "get_webelements_in_active_area", return_value=[visible, hidden]
    ) as every, patch.object(
        checkbox.element, "get_visible_elements_from_elements", side_effect=_filter(visible, parent)
    ), patch.object(
        checkbox.javascript, "execute_javascript", return_value=[[parent]]
    ), patch.object(
        checkbox.element, "get_closest_element", return_value=parent
    ) as closest:
        assert checkbox.get_checkbox_by_locator("Row text", "1") == (hidden, parent)
    assert every.call_args.kwargs["visibility"] is False
    assert closest.call_args.args == (text, [visible, parent])
