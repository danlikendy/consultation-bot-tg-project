from types import SimpleNamespace
from unittest.mock import Mock
from experiments.evidence import evidence


def test_incomplete_hits_do_not_supply_attribution():
    retriever = Mock()
    good = SimpleNamespace(text="example", source_id="doc")
    retriever.retrieve.return_value = [None, SimpleNamespace(text="anonymous"), good]
    assert evidence("query", retriever, True) == [good]
    retriever.retrieve.assert_called_once_with("query")
    retriever.retrieve.return_value = None
    assert evidence("unknown", retriever, True) == []
