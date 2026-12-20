from legaltech_monitor import InfraiClient, LegalMatter, PageSnapshot, monitor_page


def test_changed_page_sends_the_matter_alert():
    calls = []

    class FakeClient(InfraiClient):
        def scrape(self, url):
            return PageSnapshot(url, "new filing text", "new-digest")

        def send_change_alert(self, matter, snapshot):
            calls.append((matter.matter_id, snapshot.digest))
            return "msg-123"

    matter = LegalMatter("M-42", "A. Client", "https://court.example/status", "signed.pdf", "2026-12-15", "ops@example.com")
    result = monitor_page(FakeClient(api_key="test-key"), matter, "old-digest")

    assert result.changed is True
    assert result.message_id == "msg-123"
    assert calls == [("M-42", "new-digest")]
