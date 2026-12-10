from sk_assistant.models import NOT_FOUND_MESSAGE


def test_list_sources_general(service):
    docs = service.list_sources("general")
    titles = {d["title"] for d in docs}
    assert "Synthetic Handbook" in titles
    assert len(docs) == 1


def test_finance_cannot_see_hr(service):
    hits = service.search_knowledge("finance", "annual leave days")
    assert hits == [] or all("Synthetic Leave" not in h["title"] for h in hits)
    sec = service.get_document_section("finance", "hr-leave-policy", section_name="Annual Leave")
    assert sec["found"] is False
    assert sec["message"] == NOT_FOUND_MESSAGE


def test_hr_sees_hr_doc(service):
    sec = service.get_document_section("hr", "hr-leave-policy", section_name="Annual Leave")
    assert sec["found"] is True
    assert "24 days" in sec["text"]