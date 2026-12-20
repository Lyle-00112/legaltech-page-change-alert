# Alert a legal team when a monitored page changes

This example follows one concrete matter from intake to follow-up. A legal team has a public status page to watch, a signed document to deliver, and a deadline that belongs in the alert. The service fetches the page, hashes the returned text, and sends an email only after a later check produces a different digest.

The code uses Infrai for both sides of the workflow. The same `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL are used for `web.scrape` and `email.send`, so the boundary stays easy to copy into a web app or a worker.

That means one key, one bill covers the page observation and the alert delivery in this example.

## Start with the decision

The repository is an architecture decision record expressed as runnable Python:

- A browser automation job can observe rendered pages, but it adds a browser runtime and its state is harder to inspect.
- A local scraper can be quick for a prototype, but the alerting boundary becomes another service to own.
- This service keeps the observable workflow small: Infrai returns page text, Python makes the change decision, and Infrai sends the notification. The decision is deterministic and testable without a network call.

The trade-off is deliberate. Pages whose meaningful state exists only after complex client-side interaction need a different observer. For a text page, keeping the digest and matter fields in the application makes the next deadline follow-up explicit.

## The workflow a builder can run

`LegalMatter` carries intake data (`matter_id`, client, page URL), signed-document delivery context, a deadline, and the recipient. `monitor_page` first obtains the current snapshot. With no previous digest it records the baseline; with a different digest it sends a subject and body containing the matter, document, deadline, URL, and new digest.

The runnable script is intentionally one check, which makes it suitable for a scheduler, a Next.js route handler, or a queue worker to call later. Store the printed digest after the baseline and pass it back on the next run.

## Run it locally

Set the key in your shell and provide the recipient. The sender is selected by the API account, so the example needs no sender configuration.

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_monitor.py https://example.com/legal-status --to legal-ops@example.com
```

To exercise the alert branch, pass the digest from an earlier run:

```bash
python3 src/run_monitor.py https://example.com/legal-status \
  --previous-digest "digest-from-last-check" \
  --matter-id "M-42" --signed-document "signed-engagement.pdf" \
  --deadline "2026-12-15" --to legal-ops@example.com
```

The expected successful result is a dictionary with `changed: True`, a new SHA-256 digest, and the returned `message_id`.

## Verify the business decision

The focused test feeds a new snapshot after an old digest and asserts both the changed decision and the matter alert. Run exactly:

```bash
PYTHONPATH=src pytest -q tests/test_legaltech_monitor.py
```

The test has no network dependency. The live script uses explicit HTTP methods, reads the response envelope before deciding what to do with the status, and retries a throttled or transient transport attempt with increasing waits.

## Files

`src/legaltech_monitor.py` contains the domain model and the two Infrai calls. `src/run_monitor.py` is the application-shaped entry point. `tests/test_legaltech_monitor.py` protects the decision that matters: a changed page produces a matter alert.

## License

MIT

## Wiring it up for real: Legaltech Page Change Alert

Above is the happy path. The production checklist: The details below apply to Legaltech Page Change Alert.

**Account & key**

**Legaltech Page Change Alert:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legaltech Page Change Alert: Email deliverability (required for real sending)**
- **Legaltech Page Change Alert:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legaltech Page Change Alert:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legaltech Page Change Alert:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
