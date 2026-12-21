import hashlib
import unittest

from engine.data.code_view import format_code_view, parse_code_view


class CodeViewTest(unittest.TestCase):
    def test_a01_same_old_input_different_citations(self):
        prompt = "¿En qué fragmento y línea local se asigna y?"
        a = {"fragments": ["x = 1\n\ny = 2\n"], "prompt": prompt}
        b = {"fragments": ["x = 1\n", "y = 2\n"], "prompt": prompt}

        def old_input(view):
            return "\n".join([*view["fragments"], view["prompt"]]).encode("utf-8")

        original = old_input(a)
        self.assertEqual(original, old_input(b))
        self.assertEqual(len(original), 61)
        self.assertEqual(
            hashlib.sha256(original).hexdigest(),
            "abdd5e64df5450b7838d19c300560b96eb1fc453cf567b80ee2c7fe13ddac21a"
        )

        first = format_code_view(a).text
        second = format_code_view(b).text
        self.assertNotEqual(first, second)
        self.assertEqual(first, "| F0\nx = 1\n\ny = 2\n\n| P\n" + prompt)
        self.assertEqual(second, "| F0\nx = 1\n\n| F1\ny = 2\n\n| P\n" + prompt)
        for text, view, expected in ((first, a, (0, 3)), (second, b, (1, 1))):
            recovered = parse_code_view(text)
            self.assertEqual(recovered, view)
            citations = [
                (index, number)
                for index, fragment in enumerate(recovered["fragments"])
                for number, line in enumerate(fragment.split("\n"), 1)
                if line == "y = 2"
            ]
            self.assertEqual(citations, [expected])

    def test_literal_headers_in_both_fields(self):
        view = {
            "fragments": ["| F1\n| P\n", "x\n||| F0", ""],
            "prompt": "¿Qué significa esto?\r\n|| P\n"
        }
        formatted = format_code_view(view)
        self.assertTrue(formatted.text.startswith("|||| F0\n"))
        self.assertEqual(parse_code_view(formatted.text), view)
        data = formatted.text.encode("utf-8")
        for index, (start, end) in enumerate(formatted.fragment_spans):
            self.assertEqual(data[start:end], view["fragments"][index].encode("utf-8"))

    def test_fragment_and_prompt_boundaries_are_distinct(self):
        lines = ["", "a", "| P", "b", ""]
        inputs = set()
        for cut in range(1, len(lines)):
            view = {
                "fragments": ["\n".join(lines[:cut])],
                "prompt": "\n".join(lines[cut:])
            }
            text = format_code_view(view).text
            self.assertEqual(parse_code_view(text), view)
            self.assertNotIn(text, inputs)
            inputs.add(text)

    def test_utf8_spans_exclude_headers_and_separators(self):
        source = "def eco(ñ):\r\n\treturn ñ + 1\r\n"
        fragments = [source, "e\u0301 = '<pad>'  ", source]
        prompt = "¿Qué devuelve eco(2)?"
        view = {"fragments": fragments, "prompt": prompt}
        formatted = format_code_view(view)
        self.assertEqual(parse_code_view(formatted.text), view)
        data = formatted.text.encode("utf-8")
        self.assertEqual(data[27:29], "ñ".encode("utf-8"))
        self.assertEqual(len(formatted.fragment_spans), len(fragments))
        for (start, end), fragment in zip(formatted.fragment_spans, fragments):
            self.assertEqual(data[start:end], fragment.encode("utf-8"))
            self.assertEqual(data[end:end + 1], b"\n")
        start, end = formatted.prompt_span
        self.assertEqual(data[start:end], prompt.encode("utf-8"))
        self.assertEqual(end, len(data))

    def test_p21_local_and_formatted_offsets(self):
        source = "def doble(n):\n    return n * 2\n"
        formatted = format_code_view({"fragments": [source], "prompt": "¿doble(3)?"})
        self.assertEqual(formatted.fragment_spans, ((5, 36),))
        self.assertEqual(formatted.prompt_span[0], 41)
        self.assertEqual(formatted.text.encode("utf-8")[30:35], b"n * 2")

    def test_only_visible_fields_are_allowed(self):
        view = {"fragments": ["a = 1"], "prompt": "¿Dónde?"}
        self.assertEqual(format_code_view(view).text, "| F0\na = 1\n| P\n¿Dónde?")
        for key in ("expected", "task", "context_status", "family_id", "metadata"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                format_code_view({**view, key: "privado"})

    def test_invalid_inputs(self):
        for view in (
            {"fragments": []},
            {"fragments": "abc", "prompt": "p"},
            {"fragments": [1], "prompt": "p"},
            {"fragments": ["a\rb"], "prompt": "p"},
            {"fragments": ["a"], "prompt": None},
            {"fragments": ["a"], "prompt": "\ud800"}
        ):
            with self.subTest(view=view), self.assertRaises(ValueError):
                format_code_view(view)

    def test_rejects_noncanonical_headers(self):
        for text in (
            "x\np", "| F0\nx", "| F1\nx\n| P\np", "|| F0\nx\n|| P\np",
            "| F0\nx\n| P\np\n| P\nq"
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_code_view(text)

    def test_budget_counts_complete_formatted_input_and_controls(self):
        def encode(text):
            # Un ID de inicio y uno por byte para simular el límite sin BPE.
            return [256, *text.encode("utf-8")]

        view = {"fragments": ["x" * 148], "prompt": "?"}
        exact = format_code_view(view)
        self.assertEqual(len(encode(exact.text)) + 96, 256)
        self.assertTrue(exact.fits_context(encode))
        view["prompt"] += "?"
        extra = format_code_view(view)
        self.assertEqual(len(encode(extra.text)), 161)
        self.assertFalse(extra.fits_context(encode))
