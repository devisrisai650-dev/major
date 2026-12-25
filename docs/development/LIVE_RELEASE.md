# FLOOD-RISE live application

Run from the repository root on branch flood-rise-v2.

## Launch

    python -m pip install -r requirements.txt
    python -m pytest tests/test_live_gauge.py tests/test_live_warnings.py tests/test_direct_messages.py tests/test_live_message_roundtrip.py -v
    python -m uvicorn api:app --host 127.0.0.1 --port 8000

Open http://localhost:8000. Sign in as a regular user. The default dashboard uses the live NOAA gauge and NWS point alerts at Victoria, Texas. It does not synthesize missing values. The legacy research endpoints are separate.

## Email

Keep the legacy regional advisory monitor disabled for a live-only demonstration. In the local .env, not in Git:

    FLOODAI_ALERT_MONITOR_ENABLED=false
    FLOODAI_NWS_ALERT_ENABLED=false
    FLOODAI_NWS_ALERT_RECIPIENT=
    FLOODAI_NWS_USER_AGENT=FLOOD-RISE/1.0 (your authorized contact email)

Configure the existing SMTP settings locally. Use the admin SMTP test to confirm the mail path. To opt in to forwarding actual official NWS warnings, set the NWS recipient to an address you control and change FLOODAI_NWS_ALERT_ENABLED to true, then restart. Do not broadcast test notices. No active warning means no warning email is expected. The monitor runs every five minutes while the application runs, not as a guaranteed emergency service.

## Acceptance checks

- Two independent browser sessions, two registered test accounts: send, receive, reply and observe receiver inbox retrieval. A third account must not see the conversation.
- Sign in as admin and send the labeled SMTP connectivity test to the administrator only.
- Check live gauge time and official warning feed against the provider. A failed request must show unavailable, not a false all-clear.
- Automated warning fixtures must never contact SMTP.
- Turn off Wi-Fi only during a controlled local test, then restore it and refresh. Server-stored messages survive temporary receiver disconnection; a message not stored by the server is not guaranteed delivery.

## Boundaries

NWS products are forwarded rather than locally invented. Gauge stage and official notices are independent. Only the configured Victoria point is monitored. The single-recipient email monitor is not a geographically scoped subscriber service. Existing account messaging uses HTTP/SQLite and requires connectivity to the server. Receiver inbox retrieval is not proof of human reading. Real RIS/RSMA, offline peer-to-peer radio, hardware performance and emergency-grade delivery are not established. Use official warnings and emergency services.
