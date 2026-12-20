"""Run one legal matter check and print a compact result."""

import argparse

from legaltech_monitor import InfraiClient, LegalMatter, monitor_page


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a legal-tech page once")
    parser.add_argument("url")
    parser.add_argument("--previous-digest")
    parser.add_argument("--matter-id", default="matter-demo-001")
    parser.add_argument("--client", default="Example Legal Client")
    parser.add_argument("--signed-document", default="engagement-letter.pdf")
    parser.add_argument("--deadline", default="2026-12-15")
    parser.add_argument("--to", required=True)
    args = parser.parse_args()

    matter = LegalMatter(
        matter_id=args.matter_id,
        client_name=args.client,
        page_url=args.url,
        signed_document_name=args.signed_document,
        deadline=args.deadline,
        alert_to=args.to,
    )
    result = monitor_page(InfraiClient(), matter, args.previous_digest)
    print(
        {
            "changed": result.changed,
            "digest": result.snapshot.digest,
            "message_id": result.message_id,
        }
    )


if __name__ == "__main__":
    main()
