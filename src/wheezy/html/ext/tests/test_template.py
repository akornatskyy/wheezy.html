import unittest

from wheezy.html.ext.tests.test_lexer import PreprocessorMixin


class TemplatePreprocessorTestCase(PreprocessorMixin, unittest.TestCase):
    """Test the ``MakoPreprocessor``."""

    def assert_render_equal(self, template, expected, **kwargs):
        assert_template_equal(template, expected, **kwargs)

    HIDDEN = "@model.pref.hidden()!h"
    MULTIPLE_HIDDEN = "@model.prefs.multiple_hidden()"
    LABEL = "@model.username.label('<i>*</i>Username:')"
    EMPTYBOX = "@model.amount.emptybox(class_='x')!s"
    TEXTBOX = "@model.username.textbox(autocomplete='off')"
    PASSWORD = "@model.pwd.password()"
    TEXTAREA = "@model.comment.textarea()"
    CHECKBOX = "@model.remember_me.checkbox()"
    MULTIPLE_CHECKBOX = "@model.scm.multiple_checkbox(choices=scm)"
    RADIO = "@model.scm.radio(choices=scm)"
    DROPDOWN = "@model.scm.dropdown(choices=scm)"
    LISTBOX = "@model.scm.listbox(choices=scm, class_='x')"
    ERROR = "@model.username.error()"
    GENERAL_ERROR = "@model.error()"
    INFO = "@model.user_info.info()"
    GENERAL_INFO = "@message.info()"
    WARNING = "@model.user_info.warning()"
    GENERAL_WARNING = "@message.warning()"


class WheezyWhitespaceExtensionTestCase(unittest.TestCase):
    """Test the ``WhitespaceExtension``."""

    def setUp(self):
        from wheezy.html.ext.template import (
            WhitespaceExtension,
            whitespace_preprocessor,
        )

        whitespace_preprocessor1 = WhitespaceExtension.preprocessors[0]
        self.preprocess = lambda text: whitespace_preprocessor(
            whitespace_preprocessor1(text)
        )

    def test_whitespace(self):
        """"""
        assert "><" == self.preprocess("  >  < ")
        assert ">\\\na" == self.preprocess("  >\n  a")
        assert "" == self.preprocess("  ")
        assert "x" == self.preprocess("  x")
        assert "x" == self.preprocess("x  ")
        assert "<code>\n 1\n 2 </code>" == self.preprocess(
            "  <code> \n 1 \n 2 </code> "
        )
        assert "<pre>\n </pre>" == self.preprocess("  <pre> \n </pre> ")

    def test_preserve_script_whitespace(self):
        script = (
            "<script>\n"
            "  const dialog = document.querySelector('dialog')\n"
            "  if (dialog) dialog.show()\n"
            "</script>"
        )
        module = '<SCRIPT type="module">\n  console.log(`a\n\nb`)\n</SCRIPT>'
        text = f"  {script}<div>  </div>{module}  "
        assert self.preprocess(text) == f"{script}<div></div>{module}"

    def test_script_in_pre(self):
        text = "<pre>\n  before\n<script>run()</script>\n  after\n</pre>"
        assert self.preprocess(text) == text

    def test_script_with_expression(self):
        from wheezy.html.ext.template import WhitespaceExtension

        text = '@require(name)\n<script>\n  const name = "@name"\n</script>'
        assert WhitespaceExtension.preprocessors[0](text) == text
        tokens = [
            (2, "markup", '<script>\n  const name = "'),
            (3, "var", "name"),
            (3, "markup", '"\n  alert(name)\n</script><p>  </p>'),
        ]
        WhitespaceExtension.postprocessors[0](tokens)
        assert tokens[0][2] == '<script>\n  const name = "'
        assert tokens[2][2] == '"\n  alert(name)\n</script><p></p>'

    def test_multiple_scripts_with_template_expression(self):
        from wheezy.html.ext.template import WhitespaceExtension

        tokens = [
            (1, "markup", "<script>\r\n const a = 1\n\r</script>"),
            (2, "var", "value"),
            (3, "markup", "<script>\n const b = 2\n</script><div> </div>"),
        ]

        WhitespaceExtension.postprocessors[0](tokens)

        assert "\n const a = 1\n" in tokens[0][2]
        assert "\n const b = 2\n" in tokens[2][2]
        assert "<div></div>" in tokens[2][2]

    def test_preserve_whitespace(self):
        # single space is preserved at the beginning of line
        assert " x" == self.preprocess(" x")
        assert "a\\\n b" == self.preprocess("a\n b")
        assert ">\\\n a" == self.preprocess(">\n a")
        # whitespace is preserved at the end of line
        assert "b  \\" == self.preprocess("  b  \\\n  ")
        assert "a \\\nb" == self.preprocess("  a \\\n  b  ")
        assert "a \\\nb" == self.preprocess("a\n  b")

    def test_preserve_tag_case_insensitive(self):
        text = "<PRE>\n  x\n</Pre>"
        assert self.preprocess(text) == text

    def test_preserve_nested_tags(self):
        text = "<pre><code>\n  a\n</code>\n  b\n</pre>"
        assert self.preprocess(text) == text

    def test_similar_tag_names_not_preserved(self):
        assert "<prefix></prefix><p></p>" == self.preprocess(
            "<prefix>  </prefix>  <p> </p>"
        )

    def test_closing_tag_with_space(self):
        assert "<script>\n  a\n</script ><p></p>" == self.preprocess(
            "<script>\n  a\n</script >  <p> </p>"
        )

    def test_unclosed_tags_preserve_rest(self):
        for text in ("<pre>\n  a\n  b", "<script>\n  a\n  b"):
            assert self.preprocess(text) == text

    def test_stray_closing_tag(self):
        assert "</pre><p></p>" == self.preprocess("</pre>  <p> </p>")

    def test_preserved_tag_with_attributes(self):
        text = '<pre\n class="x">\n  a\n</pre>'
        assert self.preprocess(text) == text

    def test_crlf(self):
        assert "a\\\n b" == self.preprocess("a\r\n b")
        assert ">\\\na" == self.preprocess("  >\r\n  a")

    def test_blank_input(self):
        assert "" == self.preprocess("")
        assert "" == self.preprocess("\n\n  ")

    def test_adjacent_scripts(self):
        text = "<script>\n a\n</script><div> </div><script>\n b\n</script>"
        assert self.preprocess(text) == text.replace("> </", "></")

    def test_directive_before_script(self):
        text = "@if x:\n<script>\n a\n</script>"
        assert self.preprocess(text) == "@if x:\\\n<script>\n a\n</script>"

    def test_preserve_state_across_tokens(self):
        from wheezy.html.ext.template import whitespace_postprocessor

        tokens = [
            (1, "markup", "<pre>\n  a"),
            (2, "var", "x"),
            (3, "markup", "  b\n</pre>  <p> </p>"),
            (4, "markup", "  <p> </p>"),
        ]
        whitespace_postprocessor(tokens)
        assert tokens[2][2] == "  b\n</pre><p></p>"
        assert tokens[3][2] == "<p></p>"

    def test_postprocessor(self):
        from wheezy.html.ext.template import whitespace_postprocessor

        tokens = [("1", "markup", "  a")]
        whitespace_postprocessor(tokens)
        assert tokens == [("1", "markup", "a")]


class InlineExtensionTestCase(unittest.TestCase):
    """Test the ``InlineExtension``."""

    def p(self, text, fallback=False):
        from wheezy.html.ext.template import InlineExtension

        p = InlineExtension(searchpath=["."], fallback=fallback)
        p = p.preprocessors[0]
        return p(text)

    def test_inline(self):
        assert self.p('@inline("LICENSE")')

    def test_inline_fallback(self):
        assert '@include("LICENSE")' == self.p(
            '@inline("LICENSE")', fallback=True
        )

    def test_inline_not_found(self):
        import warnings

        warnings.simplefilter("ignore")
        assert not self.p('@inline("X")')
        warnings.simplefilter("default")


try:
    from wheezy.template.engine import Engine
    from wheezy.template.ext.core import CoreExtension
    from wheezy.template.loader import DictLoader

    from wheezy.html.ext.template import WidgetExtension
    from wheezy.html.utils import html_escape

    def assert_template_equal(text, expected, **kwargs):
        engine = Engine(
            loader=DictLoader(
                {"x": "@require(model, errors, message, scm)\n" + text}
            ),
            extensions=[CoreExtension(), WidgetExtension()],
        )
        engine.global_vars.update({"h": html_escape})
        value = engine.render("x", kwargs, {}, {})
        assert expected == value

except ImportError:  # pragma: nocover

    def assert_template_equal(text, expected, **kwargs):
        pass
