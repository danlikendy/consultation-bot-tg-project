import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from experiments.evidence import evidence


class EvidenceTest(unittest.TestCase):
    def test_disabled(self):
        self.assertEqual(evidence("q", None), [])

    def test_same_search_one_call(self):
        retriever = Mock()
        chunk = SimpleNamespace(text="passage", source_id="doc")
        retriever.retrieve.return_value = [chunk, SimpleNamespace(text=" ", source_id="x")]
        self.assertEqual(evidence("q", retriever), [chunk])
        retriever.retrieve.assert_called_once_with("q")

    def test_attribution_gate(self):
        retriever = Mock()
        chunk = SimpleNamespace(text="passage", source_id="")
        retriever.retrieve.return_value = [chunk]
        self.assertEqual(evidence("q", retriever), [chunk])
        self.assertEqual(evidence("q", retriever, True), [])
