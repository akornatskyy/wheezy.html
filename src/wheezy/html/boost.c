
#include <Python.h>

static const char *const REPL[] = {
    ['<'] = "&lt;", ['>'] = "&gt;", ['&'] = "&amp;", ['"'] = "&quot;"};

/* Extra output chars per input char: 3, 3, 4, 5 for < > & " else 0. */
static const unsigned char EXTRA[256] = {
    ['<'] = 3, ['>'] = 3, ['&'] = 4, ['"'] = 5};

/* EXTRA for any char width, branch-free. All special chars are below 64:
   mask the index so it stays in range, zero the result for c >= 64. */
#define EXTRA_OF(c) (EXTRA[(c) & 63] & -(unsigned)((c) < 64))

#define COUNT(T)                                                            \
    for (Py_ssize_t i = 0; i < n; i++)                                      \
        count += EXTRA_OF(((const T *)data)[i]);

/* Copy runs of plain chars with memcpy, expand each special char. */
#define ESCAPE(T)                                                           \
    {                                                                       \
        const T *in = (const T *)data;                                      \
        T *out = (T *)PyUnicode_DATA(result);                               \
        Py_ssize_t i = 0;                                                   \
        while (i < n) {                                                     \
            Py_ssize_t j = i;                                               \
            while (j < n && !EXTRA_OF(in[j])) j++;                          \
            memcpy(out, in + i, (j - i) * sizeof(T));                       \
            out += j - i;                                                   \
            if (j < n) {                                                    \
                for (const char *r = REPL[in[j]]; *r; r++)                  \
                    *out++ = *r;                                            \
                j++;                                                        \
            }                                                               \
            i = j;                                                          \
        }                                                                   \
    }

static PyObject*
escape_html_unicode(PyObject *s)
{
    const Py_ssize_t n = PyUnicode_GET_LENGTH(s);
    const int kind = PyUnicode_KIND(s);
    const void *data = PyUnicode_DATA(s);
    Py_ssize_t count = 0;

    if (kind == PyUnicode_1BYTE_KIND) {
        /* full table, no range check needed for bytes */
        for (Py_ssize_t i = 0; i < n; i++)
            count += EXTRA[((const Py_UCS1 *)data)[i]];
    }
    else if (kind == PyUnicode_2BYTE_KIND) COUNT(Py_UCS2)
    else COUNT(Py_UCS4)

    if (count == 0)
    {
        Py_INCREF(s);
        return s;
    }

    /* escapes add only ASCII, so the input's max char is still valid */
    PyObject *result = PyUnicode_New(n + count, PyUnicode_MAX_CHAR_VALUE(s));
    if (!result)
    {
        return NULL;
    }

    if (kind == PyUnicode_1BYTE_KIND) ESCAPE(Py_UCS1)
    else if (kind == PyUnicode_2BYTE_KIND) ESCAPE(Py_UCS2)
    else ESCAPE(Py_UCS4)
    return result;
}


static PyObject*
escape_html_string(PyObject *s)
{
    const Py_ssize_t s_size = PyBytes_GET_SIZE(s);
    if (s_size == 0)
    {
        Py_INCREF(s);
        return (PyObject*)s;
    }

    Py_ssize_t count = 0;
    char *start = PyBytes_AS_STRING(s);
    const char *end = start + s_size;
    char *p = start;
    while(p < end)
    {
        switch(*p++)
        {
            case '<':
            case '>':
                count += 3; break;
            case '&':
                count += 4; break;
            case '"':
                count += 5; break;
            default:
                break;
        }
    }

    if (count == 0)
    {
        Py_INCREF(s);
        return (PyObject*)s;
    }

    PyObject *result = PyBytes_FromStringAndSize(NULL, s_size + count);
    if (! result)
    {
        return NULL;
    }

    p = start;
    char *r = PyBytes_AS_STRING(result);
    while(p < end)
    {
        char ch = *p++;
        switch(ch)
        {
            case '<':
                *r++ = '&'; *r++ = 'l'; *r++ = 't'; *r++ = ';';
                break;
            case '>':
                *r++ = '&'; *r++ = 'g'; *r++ = 't'; *r++ = ';';
                break;
            case '&':
                *r++ = '&'; *r++ = 'a'; *r++ = 'm'; *r++ = 'p';
                *r++ = ';';
                break;
            case '"':
                *r++ = '&'; *r++ = 'q'; *r++ = 'u'; *r++ = 'o';
                *r++ = 't'; *r++ = ';';
                break;
            default:
                *r++ = ch;
                break;
        }
    }

    return result;
}


static PyObject*
escape_html(PyObject *self, PyObject *s)
{
    if (PyUnicode_CheckExact(s))
    {
        return escape_html_unicode(s);
    }

    if (PyBytes_CheckExact(s))
    {
        return escape_html_string(s);
    }

    if (s == Py_None) {
        return PyUnicode_FromStringAndSize(NULL, 0);
    }

    PyErr_Format(PyExc_TypeError,
                 "expected str or bytes, got %s",
                 Py_TYPE(s)->tp_name);
    return NULL;
}


static PyMethodDef module_methods[] = {
    {"escape_html", escape_html, METH_O,
        "Escapes a string so it is valid within HTML."},
    {NULL, NULL, 0, NULL}        /* Sentinel */
};


static struct PyModuleDef module_definition = {
    PyModuleDef_HEAD_INIT,
	"wheezy.html.boost",
	NULL,
	-1,
	module_methods
};

PyMODINIT_FUNC
PyInit_boost(void)
{
	return PyModule_Create(&module_definition);
}
