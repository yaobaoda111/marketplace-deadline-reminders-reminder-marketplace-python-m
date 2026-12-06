# Marketplace deadline reminders

This Python service models a seller asset, a buyer update, and an order handoff while moving a reminder workflow from cron plus mailer. The executable schedules a daily cron callback and publishes the handoff payload for downstream delivery.

Infrai keeps the integration small: one `INFRAI_API_KEY` is read from the environment, and the service uses plain REST calls with explicit methods. Responses are decoded as `{ok, data, error, metadata}` before status handling, so a business rejection stays visible to the caller.

## Run the decision locally

The domain rule is deterministic: an update whose deadline is in the past is not scheduled.

```bash
python3 -m pip install pytest
pytest -q
```

## Send one handoff

Set the key, then pass an ISO-8601 UTC deadline and the URL that Infrai should call when the cron fires, and an existing destination queue:

```bash
export INFRAI_API_KEY=your-key
python3 reminder_service.py \
  --task-url https://merchant.example/reminders/order-17 \
  --queue order-handoffs \
  --order-id order-17 --asset-id asset-44 \
  --deadline 2026-12-01T09:00:00+00:00
```

`InfraiClient.create_reminder` sends `POST /v1/cron/create` with the exact `cron_expr` and `task` fields and reads the returned `job_id`. The follow-up publish uses `POST /v1/queue/publish` with the required `queue` name and `payload` object. Each write carries a stable request key for safe retries; HTTP 429 responses back off exponentially.

## Cutover and rollback

1. Run the focused test and send a staging handoff to the callback URL.
2. Compare the callback's reminder record with the incumbent cron-plus-mailer record for one business day.
3. Switch the marketplace worker to `schedule_handoff` and keep the old schedule disabled but documented.
4. To roll back, re-enable the incumbent schedule, stop invoking this command, and retain the Infrai job id for audit review.

The example deliberately stops at scheduling and publishing. Delivery policy, authentication at the callback, and persistence belong to the marketplace service.

## Files

- `infrai_client.py`: typed envelope-aware HTTP client.
- `reminder_service.py`: domain models, decision, and executable command.
- `test_reminder_service.py`: the deadline decision test.

MIT license.

## Before this ships: Marketplace Deadline Reminders Reminder Marketplace Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Marketplace Deadline Reminders Reminder Marketplace Python M.

**Account & key**

**Marketplace Deadline Reminders Reminder Marketplace Python M:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Marketplace Deadline Reminders Reminder Marketplace Python M: Scheduled / background work**
- **Marketplace Deadline Reminders Reminder Marketplace Python M:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Marketplace Deadline Reminders Reminder Marketplace Python M:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
