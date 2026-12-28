import re

from wheezy.html.ext.lexer import (
    InlinePreprocessor,
    Preprocessor,
    WhitespacePreprocessor,
)


class WheezyPreprocessor(Preprocessor):
    def __init__(self):
        super().__init__(
            r"@((?P<expr>.+?)\."
            r"(?P<widget>%(widgets)s){1}\((?P<params>.*?)\)\s*?"
            r"(?P<expr_filter>((?<!!)!\w+(!\w+)*|)))(?=\s|$)"
        )

    EXPRESSION = "@%(expr)s%(expr_filter)s"

    ERROR_CLASS0 = """\\
@if '%(name)s' in errors:
 class="error"\\
@end
"""

    ERROR_CLASS1 = """\\
@if '%(name)s' in errors:
 class="error %(class)s"\\
@else:
 class="%(class)s"\\
@end
"""

    MULTIPLE_HIDDEN = """\\
@for item in %(value)s:
<input type="hidden" name="%(name)s" value="@item%(expr_filter)s" />\
@end
"""

    INPUT = """\\
<input id="%(id)s" name="%(name)s" type="%(type)s"%(attrs)s%(class)s\\
@if %(value)s%(condition)s:
 value="@%(func)s%(expr_filter)s" />\\
@else:
 />\\
@end
"""

    CHECKBOX = """\\
<input id="%(id)s" name="%(name)s" type="checkbox" \
value="1"%(attrs)s%(class)s\\
@if %(value)s:
 checked="checked"\\
@end
 />"""

    MULTIPLE_CHECKBOX = """\\
@for key, text in %(choices)s:
<label%(attrs)s%(class)s><input id="%(id)s" name="%(name)s" type="checkbox" \
value="1"%(attrs)s%(class)s\\
@if key in %(value)s:
 checked="checked"\\
@end
 />@text%(expr_filter)s</label>\\
@end
"""

    RADIO = """\\
@for key, text in %(choices)s:
<label%(attrs)s%(class)s>\
<input type="radio" name="%(name)s"%(attrs)s \
value="@key%(expr_filter)s"%(class)s\\
@if key == %(value)s:
 checked="checked"\\
@end
 />@text%(expr_filter)s</label>\\
@end
"""

    SELECT = """\\
<select id="%(id)s" name="%(name)s"%(attrs)s%(class)s>\\
@for key, text in %(choices)s:
<option value="@key%(expr_filter)s"\\
@if key == %(value)s:
 selected="selected"\\
@end
>@text%(expr_filter)s</option>\\
@end
</select>"""

    MULTIPLE_SELECT = """\\
<select id="%(id)s" name="%(name)s" multiple="multiple"%(attrs)s%(class)s>\\
@for key, text in %(choices)s:
<option value="@key%(expr_filter)s"\\
@if key in %(value)s:
 selected="selected"\\
@end
>@text%(expr_filter)s</option>\\
@end
</select>"""

    ERROR = """\\
@if '%(name)s' in errors:
<span%(attrs)s>@errors['%(name)s'][-1]%(expr_filter)s</span>\\
@end
"""

    MESSAGE = """\\
@if %(value)s:
<span%(attrs)s>%(info)s</span>\\
@end
"""


class WidgetExtension:
    preprocessors = [WheezyPreprocessor()]


RE_PRESERVE_TAG = re.compile(
    r"(</?(?:pre|code|script))(?=[\s>])", re.IGNORECASE
)
# Leave '<' in the preceding chunk so '$' won't strip the newline
# between a template directive and the opening script tag.
RE_SCRIPT = re.compile(
    r"(?<=<)script(?=[\s>]).*?</script\s*>", re.IGNORECASE | re.DOTALL
)

_whitespace = WhitespacePreprocessor(
    rules=[
        (re.compile(r"^ [ \t]+", re.MULTILINE), r""),
        (re.compile(r">\s+<", re.MULTILINE), r"><"),
        (re.compile(r"(?<![>\\])\n(?=\w)", re.MULTILINE), r" \\\n"),
        (re.compile(r"\s*(?<!\\)\n", re.MULTILINE), r"\\\n"),
    ],
)


def whitespace_preprocessor(text, **kwargs):
    tokens = [(1, "markup", text)]
    whitespace_postprocessor(tokens)
    return tokens[0][2]


def whitespace_postprocessor(tokens):
    # A template expression can split a script across markup tokens.
    closing_tag = None
    for i, (lineno, token, value) in enumerate(tokens):
        if token != "markup":
            continue
        parts = RE_PRESERVE_TAG.split(value)
        for j, part in enumerate(parts):
            if j % 2:
                if part.lower() == closing_tag:
                    closing_tag = None
                elif closing_tag is None and not part.startswith("</"):
                    closing_tag = "</" + part[1:].lower()
            elif closing_tag is None:
                parts[j] = _whitespace(part)
        tokens[i] = (lineno, token, "".join(parts))


class WhitespaceExtension:
    preprocessors = [
        WhitespacePreprocessor(
            rules=[(re.compile(r"\s+$", re.MULTILINE), r"")],
            ignore_rules=[RE_SCRIPT],
        )
    ]

    postprocessors = [whitespace_postprocessor]


RE_INLINE = re.compile(r'@inline\(("|\')(?P<path>.+?)\1\)', re.MULTILINE)


class InlineExtension:
    """Inline preprocessor. Rewrite @inline("...") tag with
    file content. If fallback is ``True`` rewrite to
    @include("...") tag.

    >>> t = '1 @inline("master.html") 2'
    >>> m = RE_INLINE.search(t)
    >>> m.group('path')
    'master.html'
    >>> t[:m.start()], t[m.end():]
    ('1 ', ' 2')
    >>> m = RE_INLINE.search(' @inline("shared/footer.html")')
    >>> m.group('path')
    'shared/footer.html'
    """

    def __init__(self, searchpath, fallback=False):
        strategy = (
            fallback and (lambda path: '@include("' + path + '")') or None
        )
        self.preprocessors = [
            InlinePreprocessor(RE_INLINE, searchpath, strategy)
        ]
