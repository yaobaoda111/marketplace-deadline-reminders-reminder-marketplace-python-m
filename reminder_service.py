"""Schedule a marketplace deadline reminder and publish the handoff update."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone

from infrai_client import InfraiClient


@dataclass(frozen=True)
class SellerAsset:
    asset_id: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    order_id: str
    deadline: datetime
    message: str


@dataclass(frozen=True)
class OrderHandoff:
    seller: SellerAsset
    buyer: BuyerUpdate


def reminder_due(update: BuyerUpdate, now: datetime) -> bool:
    """A reminder is due only while the deadline is still in the future."""
    return now.astimezone(timezone.utc) < update.deadline.astimezone(timezone.utc)


def schedule_handoff(handoff: OrderHandoff, task_url: str, client: InfraiClient, now: datetime, queue: str) -> str | None:
    if not reminder_due(handoff.buyer, now):
        return None
    job = client.create_reminder(
        cron_expr="0 9 * * *",
        task=task_url,
        request_key=f"order-reminder:{handoff.buyer.order_id}",
    )
    client.publish_update(
        queue,
        {"order_id": handoff.buyer.order_id, "asset_id": handoff.seller.asset_id, "message": handoff.buyer.message},
        request_key=f"handoff:{handoff.buyer.order_id}",
    )
    return job.job_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Schedule a marketplace order deadline reminder")
    parser.add_argument("--task-url", required=True)
    parser.add_argument("--queue", required=True, help="Destination queue name")
    parser.add_argument("--order-id", required=True)
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--deadline", required=True, help="ISO-8601 UTC timestamp")
    args = parser.parse_args()
    handoff = OrderHandoff(SellerAsset(args.asset_id, "order asset"), BuyerUpdate(args.order_id, datetime.fromisoformat(args.deadline), "Deadline reminder"))
    job_id = schedule_handoff(handoff, args.task_url, InfraiClient(), datetime.now(timezone.utc), args.queue)
    print({"scheduled": job_id is not None, "job_id": job_id})


if __name__ == "__main__":
    main()
