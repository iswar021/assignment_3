from sk_assistant.eval.scoring import answer_matches, citation_matches
from sk_assistant.models import REFUSAL_PHRASE


def test_refusal_exact():
    assert answer_matches(REFUSAL_PHRASE, REFUSAL_PHRASE)
    assert not answer_matches(REFUSAL_PHRASE, "maybe")


def test_citation_fuzzy():
    ok = citation_matches(
        "Leave Policy v2, Annual Leave",
        [{"title": "Leave Policy", "section": "Annual Leave"}],
    )
    assert ok