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
import inspect
import time
import traceback
import types
from functools import wraps
from typing import Any, Callable

try:
    from robot.api import logger

    # robot.libraries.Dialogs needs tkinter, which is missing from many Python
    # builds (e.g. pyenv/Homebrew on macOS). It is only used for the DEV_MODE
    # pause, so keep the rest of the library usable without it.
    try:
        from robot.libraries import Dialogs
    except ImportError:  # includes ModuleNotFoundError
        Dialogs = None  # type: ignore[assignment]
    from robot.libraries.BuiltIn import BuiltIn, RobotNotRunningError
    from robot.utils import timestr_to_secs as _timestr_to_secs

    from QWeb import custom_config
    from QWeb.internal import locator, util
    from QWeb.internal.config_defaults import CONFIG
    from QWeb.keywords import (
        ajax,
        alert,
        bidi,
        blocks,
        browser,
        checkbox,
        config,
        cookies,
        debug,
        download,
        dragdrop,
        dropdown,
        element,
        file,
        frame,
        icon,
        input_,
        javascript,
        lists,
        mouse,
        screenshot,
        table,
        text,
        window,
    )

# Print system exit message. This can happen on fresh linux when tkinter
# dependencies are not installed. This is a workaround as normally system
# exit message is not cathced by robot framework / debugger.
except SystemExit as se:
    raise Exception(se) from se  # pylint: disable=W0719


DEFAULT_RUN_ON_FAILURE_KEYWORD = "Log Screenshot"


class QWeb:
    r"""
    .. image:: https://github.com/qentinelqi/qweb/raw/master/images/qweb_logo_256.png

    QWeb is a `Robot Framework <https://robotframework.org/>`_ library for web testing and
    automation. It can also be used directly from Python. Keywords describe the interaction,
    and the keyword name tells which locator strategy is used.

    The library offers:

    - **Human-readable syntax**: Keywords and locator arguments that describe the interaction.
    - **Text-first locators**: Visible text, labels, nearby anchors and attribute values.
      CSS and XPath when a more precise match is needed.
      | `Locators`_
    - **Anchors**: Used to pinpoint specific instances of web elements with the same locator.
      | `Anchors`_
    - **Visibility**: By default interacting with visible elements only, but allowing access to
      hidden elements when needed.
      | `Visibility`_
    - **Shadow DOM support**: Allows interaction with elements inside a shadow DOM, which are
      encapsulated from the main document.
      | `Shadow_dom`_
    - **Automatic waits**: Automatically handling latencies etc. via automatic wait times.
      | `Waits`_
    - **Automatic frame handling**: Automatically moving between frames and finding elements from
      any embedded frame.
    - And many more features...


    Driver Management
    -----------------
    QWeb uses the Selenium WebDriver internally to interact with a web browser.
    Since QWeb 3.0.0 / Selenium 4.10.0 `browser drivers` can be automatically downloaded and
    installed using Selenium Manager, provided that driver is not found in PATH.
    Alternatively you can still manually download and install drivers or let 3rd party
    utilities like Webdriver Manager do it for you.

    For Chrome `browser_version` can also be given; if your locally installed Chrome matches
    this version, it will be used. If not, a suitable version of `Chrome for Testing` will be
    automatically downloaded

    .. _Locators:

    Locator strategies
    ------------------
    QWeb is text-first. A test can name what the user sees, and use an explicit selector when
    that is the clearer way to identify the element.

    **Prefer the simplest locator that uniquely and reliably identifies the intended element.**

    Text and attribute locators keep test cases readable and reduce dependencies on the page
    structure. CSS and XPath provide greater precision when the match depends on structure or
    on stable attributes. These are different levels of abstraction, not a ranking of
    reliability. A well-built CSS selector can be more reliable than a text locator.

    **One keyword family per locator type**

    QWeb has a separate keyword family for each kind of locator, and the end of the keyword name
    tells which one is used:

    =============  ==========================================  ==================================
    Keywords       Locator                                     Examples
    =============  ==========================================  ==================================
    **\*Text**     Visible UI text                             ClickText, VerifyText, HoverText
    **\*Item**     An attribute value (title, alt, id, ...)    ClickItem, VerifyItem, HoverItem
    **\*Element**  XPath, or CSS selector with ``css\=``       ClickElement, VerifyElement
    **\*Icon**     Reference image                             ClickIcon, VerifyIcon
    =============  ==========================================  ==================================

    This is why a QWeb locator needs no prefix or type hint, and QWeb never has to guess whether
    ``Save`` is a text, an attribute value or a selector:

    - Each family has search rules made for its locator type. **\*Text** keywords prefer
      clickable elements when clicking and support textual anchors, **\*Item** keywords look
      through attribute values of elements without visible text, and **\*Element** keywords
      match exactly what the XPath or CSS selector says.
    - The keyword name tells the reader what is being matched. ``ClickText    Save`` and
      ``ClickItem    Save`` read differently, and a change from one to the other is visible in
      the test.
    - Settings and arguments stay meaningful for their family, for example ``PartialMatch`` for
      texts or ``index`` for XPath and CSS matches.

    **Text**

    Visible text is often the simplest locator. Examples:

    .. code-block:: robotframework

        *** Test Cases ***
        Example test case using textual locators
            OpenBrowser         https://qentinelqi.github.io/shop       chrome
            VerifyText          The animal friendly clothing company
            ClickText           Scar the Lion
            ...
            # finds input field based on label
            TypeText            Username        myusername@test.com

    **Attribute values (Item)**

    If there is no visible UI text available, it's possible to find elements using any attribute
    value the element has. In the simplest form you can hover over an element and see the alt
    text/title value, if available. **\*Item** keywords (ClickItem, VerifyItem, VerifyNoItem,
    HoverItem, IsItem, ClickItemWhile, ClickItemUntil) match any attribute value of common
    elements such as links, buttons, images, icons and list items. Typical targets are icons and
    image buttons with a ``title``, ``alt``, ``aria-label`` or ``data-icon`` attribute. Use
    ``tag`` to limit the search to one element type.

    Examples:

    .. code-block:: robotframework

        *** Test Cases ***
        Example test case using attribute values as locators
            OpenBrowser    https://www.google.com      chrome
            # finds input field based on attribute title value
            TypeText            Search                     Copado Robotic Testing
            ClickItem           Clear search
            ClickItem           Reset       tag=custom_button

    **Xpaths and CSS selectors (Element)**

    Xpaths and CSS selectors (with the ``css\=`` prefix, see `Css_locators`_) are also supported as
    locators. These are mostly used by QWords ending with ***Element**. A locator without a
    prefix is an XPath. Every equal sign ``=`` in the locator must be escaped with a backslash.

    .. code-block:: robotframework

        *** Test Cases ***
        Example test case using xpaths as locators
            OpenBrowser         https://qentinelqi.github.io/shop    chrome
            VerifyElement       //ul[@class\="product-list"]
            ClickText           Our Story
            VerifyNoElement     xpath\=//ul[@class\="product-list"]
            VerifyElement       css\=ul.product-list > li

    .. caution:: Xpath locators do not work in Shadow DOM. If your web application uses
       Shadow DOM’s, use **\*Text** and **\*Item** keywords, or ``css\=`` locators with
       basic selectors (see `Css_locators`_).

    **Icons / images**

    Bitmap/image comparison can also be used.
    In that case, you need to have a reference image and it will be found (or clicked) on
    a screen.
    Typically image comparison tends to be a bit harder to maintain.

    .. code-block:: robotframework

        *** Test Cases ***
        Example test case using reference image as locator
            SetConfig           LogMatchedIcons    True  # Log matched image to logs
            OpenBrowser         https://qentinelqi.github.io/shop    chrome
            VerifyIcon          paw.png
            ClickIcon           cart.png

    .. note:: Keywords for using icons/images have a naming convention **\*Icon**.
      (ClickIcon, VerifyIcon etc.)

    **Keywords that work with several locator types**

    Some keywords are not tied to one family:

    - Input keywords (TypeText, TypeSecret, VerifyInputValue, VerifyInputStatus,
      VerifyInputElement, GetInputValue, UploadFile, PressKey) find the field by its label text,
      by an attribute value such as a placeholder, by an XPath (``//`` or ``xpath\=`` prefix) or
      by a ``css\=`` locator.
    - Dropdown and checkbox keywords (DropDown, VerifySelectedOption, ClickCheckbox, ...) find
      the field by its label text, by an attribute value or by an XPath.
    - GetWebElement, GetAttribute, VerifyAttribute and GetCoordinates use an XPath or a
      ``css\=`` locator by default. With ``element_type`` they search like the other families:
      ``element_type=text``, ``item``, ``input``, ``dropdown`` or ``checkbox``.
    - GetText and VerifyElementText find the element by its text, by an attribute value with
      ``tag``, by an XPath (containing ``//``) or by a ``css\=`` locator.
    - **\*Element** keywords also accept an attribute value with ``tag``, e.g.
      ``ClickElement    click_me    tag=button``.

    .. code-block:: robotframework

        TypeText            Username                  myusername@test.com   # label text
        TypeText            xpath\=//input[@id\="user"]    myusername@test.com
        TypeText            css\=input#user          myusername@test.com
        ${elem}=            GetWebElement             Log In          element_type=text
        ${elem}=            GetWebElement             css\=button.login
        ${price}=           GetText                   css\=#cart .total
        ${value}=           GetAttribute              Country         value    element_type=dropdown

    .. _Css_locators:

    CSS locators
    ------------
    Keywords ending with **\*Element** (ClickElement, VerifyElement, VerifyNoElement, IsElement,
    RightClick, HoverElement, GetElementCount) as well as GetWebElement, GetAttribute,
    VerifyAttribute, GetCoordinates, GetText, VerifyElementText and the input keywords (TypeText,
    TypeSecret, VerifyInputValue, VerifyInputStatus, VerifyInputElement, GetInputValue,
    UploadFile, PressKey) accept a CSS selector when the locator starts with ``css\=``.
    Without a prefix, a locator is still an XPath for the **\*Element** keywords, and a text,
    an attribute value or an XPath for the other keywords.

    .. code-block:: robotframework

        ClickElement      css\=button.primary
        VerifyElement     css\=#user-menu > li:nth-child(2)
        ClickElement      css\=input[name\="email"]
        ClickElement      css\=li.item          index=2
        ${total}=         GetText               css\=#cart .total
        VerifyElementText css\=li.item          Item 2    anchor=2
        TypeText          css\=input[name\="email"]    user@example.com

    .. important:: Every equal sign ``=`` in the locator must be escaped with a backslash,
       including the one after ``css``: ``css\=input[name\="email"]``. Otherwise Robot Framework
       reads the locator as a named argument. The same rule applies to XPaths.

    A ``css\=`` locator works like an XPath locator: the keyword waits until the timeout, uses the
    same visibility rules, searches all frames and picks a match with ``index`` (``anchor`` in
    GetText and VerifyElementText, where it must be a number). The matched element itself is
    used: ClickElement doesn't look for a clickable parent or child, and TypeText doesn't look
    for the closest input field, so the selector must match the input, textarea or editable
    element.
    A valid selector that matches nothing is retried until the timeout, but a selector with
    invalid syntax (for example ``css\=div[``) fails at once.

    The ``tag`` argument is ignored with a ``css\=`` locator, with a warning in the log.
    Put the tag or attribute into the selector instead, e.g.
    ``css\=button[data-id\="save"]``. ``element_type=css`` still works but is deprecated.

    **Text filters**

    Plain CSS can't match text. ``:has-text("...")`` means the element's visible text contains
    the given text. ``:text-is("...")`` means the whole visible text equals it. A filter applies
    to the element it is written on. It can share that element with other CSS, it can be repeated,
    and each alternative in a selector list can have its own filter. To reach an element that has
    no text of its own, put the filter on the parent or sibling that does:

    .. code-block:: robotframework

        ClickElement      css\=div.card:has-text("Hello")
        VerifyElement     css\=button:text-is("Save")
        VerifyElement     css\=p:has-text('Say "hi"')
        ClickElement      css\=button:has-text("Save"):enabled
        ClickElement      css\=div:has-text("Hello") > button
        ClickElement      css\=label:has-text("Status") + input
        # matches either one, whichever is found
        ClickElement      css\=label:has-text("Status"), .field:has-text("Status")

    - Matching is always case-sensitive. Whitespace in the element's text is trimmed and
      collapsed before comparing. The ``PartialMatch`` and ``CaseInsensitive`` settings and the
      ``partial_match`` argument don't affect text filters. (Anchor texts still follow them.)
    - Filters on the same element must all match.
    - If one match contains another, for example a card inside a card, only the innermost one
      is kept. When the filter is on an earlier element, as in ``div:has-text("Hello") > button``,
      only the matches that lead to a visible result count: a title inside the card that has the
      text but no button is skipped. ``index`` is applied after that.
    - A selector list returns each matching element once. ``index`` counts as it does without
      filters: elements in the viewport first, in document order.
    - After a filter, write a space or a combinator before the next element:
      ``div:has-text("Hello") button``, not ``div:has-text("Hello")button``.
    - A filter can't be placed inside ``:has()``, ``:not()``, ``:is()`` or ``:where()``.
    - The text can be in double or single quotes. Inside the quotes a backslash escapes the
      next character; in Robot Framework source write it as ``\\``, e.g.
      ``:has-text("Say \\"hi\\"")``. Write two or more consecutive spaces as ``${SPACE}``.

    **Shadow DOM**

    With ``SetConfig    ShadowDOM    True``, ``css\=`` locators also search open shadow roots.
    Each shadow tree is searched on its own, so a selector can't cross a shadow boundary:
    ``css\=button.save`` finds a button inside a component's shadow root, but
    ``css\=my-component button.save`` doesn't. Closed shadow roots, ``::part()`` and
    ``::slotted()`` are not supported. Matches in the main document come first, then matches in
    shadow roots in document order; ``index`` counts in that order.

    .. _Anchors:

    Anchors
    -------
    When a locator identifies multiple elements, ``anchors`` can be used to pinpoint a
    specific instance. Anchor can be another nearby text or a numeric index.

    .. code-block:: robotframework

        ClickText    Login      anchor=Cancel  # Textual anchor
        ClickText    Login      anchor=3       # Numeric anchor

    .. _Shadow_dom:

    Shadow DOM
    ----------
    Shadow DOM is a web standard that allows for encapsulation of styling and markup in web
    components. It's like a lightweight document inside the main document, with its own set of
    elements. Elements inside a shadow DOM are not directly accessible using traditional locators
    like XPath, and a plain CSS selector only searches one tree at a time.

    Special methods or settings are often required in automation frameworks to interact with
    elements inside a shadow DOM. QWeb provides support for elements inside a shadow DOM, which are
    encapsulated from the main document. To enable searching elements inside the shadow DOM, use:

    .. code-block:: robotframework

        SetConfig   ShadowDOM    True  # or 'on'

    .. tip::
       Any QWeb keyword accepting locator as a **text** or **attribute value** will work with
       elements inside a shadow DOM. ``css\=`` locators work too, as long as the selector
       doesn't cross a shadow boundary (see `Css_locators`_).

    .. important:: SetConfig ShadowDOM    True    must be used to enable element search inside
       a shadow DOM

    .. caution:: Some keywords, for example GetWebElement, work with many locator types.

    These keywords work with elements inside a shadow DOM when text or attribute values are used
    as a locator. Note that some of these keywords may require you to give an additional argument,
    for example:

    .. code-block:: robotframework

        SetConfig   ShadowDOM       True
        ${elem}     GetWebelement   Log In    element_type=text

    .. _Visibility:

    Visibility
    ----------
    In web automation, visibility refers to whether a web element is visible to the user or not.
    An element might exist in the DOM (Document Object Model) but may not be visible due to
    various reasons like CSS styles (e.g., display: none) or even by mistake.
    Automation frameworks often provide ways to interact only with visible elements,
    as invisible elements are typically not interactable by the user.

    QWeb by default finds only visible elements, but provides support for elements that are not
    visible by default.

    .. code-block:: robotframework

        ClickText   Login       visibility=False  # extend one element search to invisible elements

        SetConfig   Visibility  False  # extend element search to invisible elements globally

    .. _Waits:

    Automatic Wait Times
    --------------------
    QWeb automatically handles latencies by introducing wait times.
    This ensures that the automation script waits for the web elements to load or become
    interactable before performing actions, reducing the chances of test failures due to element
    not found or not interactable errors.

    There should not be reason to use **Sleep** keyword or such except in very exceptional cases.
    Almost all QWords have an inbuilt timeout, i.e they keep re-trying to find elements and do
    their action until action succeeds OR until timeout limit is reached.
    By default this timeout limit is 10 seconds.

    You can change this timeout temporarily by giving an argument timeout:

    .. code-block:: robotframework

        # only wait 3 seconds for element to appear
        VerifyText      Username    timeout=3

        # wait max 30 seconds for element to appear
        ClickText       Login       timeout=30

    You can also change timeouts for every keyword (globally) with SetConfig:

    .. code-block:: robotframework

        SetConfig       DefaultTimeout    60
        # would wait 60 seconds for text to appear before failing
        VerifyText      Username
        # would wait max 60 seconds for element to appear
        ClickText       Login

    .. tip:: It's preferable to use QWeb's automatic wait times instead of Sleep keyword.

       - **Sleep** keyword waits for the specified amount of time.
       - QWeb automatically waits until element is visible or until timeout limit is reached and
         then continue.

    """

    ROBOT_LIBRARY_SCOPE = "Global"

    def __init__(self, run_on_failure_keyword: str = DEFAULT_RUN_ON_FAILURE_KEYWORD) -> None:
        """Initializes the QWeb library and adds all the keywords to the instance.

        - ``run_on_failure_keyword``:
          The keyword to run when a failure occurs. Default is "Log Screenshot".

        """
        self._run_on_failure_keyword = run_on_failure_keyword
        for module in (
            alert,
            browser,
            window,
            frame,
            element,
            text,
            checkbox,
            input_,
            javascript,
            screenshot,
            custom_config,
            download,
            table,
            dropdown,
            cookies,
            config,
            icon,
            dragdrop,
            lists,
            file,
            debug,
            ajax,
            blocks,
            mouse,
            bidi
        ):
            for name in dir(module):
                if not name.startswith("_"):
                    attr = getattr(module, name)
                    if isinstance(attr, types.FunctionType):
                        attr = self._run_on_failure_decorator(attr)
                        attr = self._xpath_decorator(attr)
                        setattr(self, name, attr)

    def _run_on_failure_decorator(self, keyword_method: Callable[..., Any]) -> Callable[..., None]:
        """Decorator method for keywords.

        If keyword fails then this method executes self.run_on_failure_keyword.
        """

        @wraps(keyword_method)  # Preserves docstring of the original method.
        def inner(*args: Any, **kwargs: Any) -> None:  # pylint: disable=R1710
            kwargs = {k.lower(): v for k, v in kwargs.items()}  # Kwargs keys to lowercase
            if "type_secret" not in str(keyword_method):
                logger.debug("args: {}, kwargs: {}".format(args, kwargs))
            try:
                time.sleep(_timestr_to_secs(kwargs.get("delay", CONFIG["Delay"])))
                run_before = CONFIG["RunBefore"]
                valid_pw = ["click", "get_text", "drop_down"]
                if run_before and any(pw in str(keyword_method) for pw in valid_pw):
                    logger.info("executing run before kw {}".format(run_before))
                    # robot fw or python syntax
                    if isinstance(run_before, list):
                        BuiltIn().run_keyword(run_before[0], *run_before[1:])
                    elif util.is_py_func(run_before):
                        eval(run_before)  # pylint: disable=W0123
                    else:
                        BuiltIn().run_keyword(run_before)
                logger.trace(f"{keyword_method=}")
                logger.trace(f"{args=}, {kwargs=}")
                return keyword_method(*args, **kwargs)
            except Exception as e:  # pylint: disable=W0703
                logger.debug(traceback.format_exc())
                logger.info(str(e))
                if not self._is_run_on_failure_keyword(keyword_method) and not util.par2bool(
                    kwargs.get("skip_screenshot", False)
                ):
                    self._handle_run_on_failure()

                devmode = util.par2bool(util.get_rfw_variable_value("${DEV_MODE}", False))
                if devmode and not config.get_config("Debug_Run"):
                    if Dialogs is None:
                        logger.warn(
                            "DEV_MODE pause on failure requires tkinter, which is not "
                            "available in this Python installation. Skipping pause."
                        )
                        raise
                    Dialogs.pause_execution(
                        "Keyword {} {} {} failed. \n" "Got {}".format(
                            str(keyword_method).split(" ")[1].upper(), str(args), str(kwargs), e
                        )
                    )
                    debug.debug_on()
                else:
                    raise

        return inner

    def _handle_run_on_failure(self) -> None:
        """Helper function to run the registered run_on_failure keyword."""
        # if default, embed screenshot kw directly for log readability
        if self._run_on_failure_keyword == DEFAULT_RUN_ON_FAILURE_KEYWORD:
            screenshot.log_screenshot()
        else:
            try:
                BuiltIn().run_keyword(self._run_on_failure_keyword)
            except RobotNotRunningError:
                logger.debug("Robot not running")

    @staticmethod
    def _xpath_decorator(keyword_method: Callable[..., Any]) -> Callable[..., Callable[..., Any]]:
        """Decorator method for selector-attribute. If selector attribute
        is given, method uses it's value and text to form simple xpath
        locator.
        """

        uses_css_locator = keyword_method.__name__ in locator.CSS_LOCATOR_KEYWORDS.get(
            keyword_method.__module__, ()
        )

        @wraps(keyword_method)  # Preserves docstring of the original method.
        def create_xpath(*args: Any, **kwargs: Any) -> Callable[..., Any]:
            """Handle xpath before passing it to keyword."""
            if uses_css_locator:
                QWeb._drop_kwargs_ignored_with_css(keyword_method, args, kwargs)
            args_list = list(args)
            if "selector" in kwargs:
                attr_value = str(args_list[0])
                args_list[0] = '//*[@{}="{}"]'.format(kwargs["selector"], attr_value)
                del kwargs["selector"]
                args = tuple(args_list)
            return keyword_method(*args, **kwargs)

        return create_xpath

    @staticmethod
    def _drop_kwargs_ignored_with_css(
        keyword_method: Callable[..., Any], args: tuple, kwargs: dict
    ) -> None:
        """Remove selector= and tag= when a keyword gets a css= locator.

        Both would turn the locator into an attribute search, so they are ignored
        with a warning. Not applied when element_type is given (locator is then
        a text, input label etc.).
        """
        if not any(name in kwargs for name in locator.IGNORED_WITH_CSS):
            return
        try:
            bound = inspect.signature(keyword_method).bind_partial(*args, **kwargs)
        except TypeError:
            return  # let the keyword report the argument error
        first_arg = next(iter(bound.arguments.values()), None)
        if not locator.is_css_locator(first_arg) or bound.arguments.get("element_type"):
            return
        for name in locator.IGNORED_WITH_CSS:
            if name in kwargs:
                del kwargs[name]
                logger.warn(
                    f"{name}= is ignored with a css= locator ({first_arg}). "
                    "Put the tag or attribute in the selector instead, "
                    'e.g. css\\=button.primary or css\\=[data-id\\="x"].'
                )

    def _is_run_on_failure_keyword(self, method: Callable[..., Any]) -> bool:
        """Helper function to find out if method name is the
        one registered as kw to run on failure"""
        return self._run_on_failure_keyword.replace(" ", "_").lower() == method.__name__


# pylint: disable=wrong-import-position
from ._version import get_versions  # noqa: E402

__version__ = get_versions()["version"]
del get_versions
