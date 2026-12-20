import hashlib
import json

from backend.models import AuditEvent, utc_now


def calculate_event_hash(
    artwork_id,
    version_id,
    actor_id,
    action,
    details,
    previous_hash,
    created_at
):

    payload = {
        "artwork_id": artwork_id,
        "version_id": version_id,
        "actor_id": actor_id,
        "action": action,
        "details": details,
        "previous_hash": previous_hash,
        "created_at": created_at.isoformat()
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def add_audit_event(
    db,
    artwork_id,
    version_id,
    actor_id,
    action,
    details=None
):

    details = details or {}

    previous_event = db.query(AuditEvent).filter(
        AuditEvent.artwork_id == artwork_id
    ).order_by(
        AuditEvent.id.desc()
    ).first()

    previous_hash = (
        previous_event.event_hash
        if previous_event else None
    )

    created_at = utc_now()

    event_hash = calculate_event_hash(
        artwork_id,
        version_id,
        actor_id,
        action,
        details,
        previous_hash,
        created_at
    )

    event = AuditEvent(
        artwork_id=artwork_id,
        version_id=version_id,
        actor_id=actor_id,
        action=action,
        details=details,
        previous_hash=previous_hash,
        event_hash=event_hash,
        created_at=created_at
    )

    db.add(event)

    db.flush()

    return event


def verify_audit_history(db, artwork_id):

    events = db.query(AuditEvent).filter(
        AuditEvent.artwork_id == artwork_id
    ).order_by(
        AuditEvent.id.asc()
    ).all()

    previous_hash = None

    for event in events:

        if event.previous_hash != previous_hash:

            return {
                "valid": False,
                "event_id": event.id,
                "reason": "Broken audit chain"
            }

        expected_hash = calculate_event_hash(
            event.artwork_id,
            event.version_id,
            event.actor_id,
            event.action,
            event.details,
            event.previous_hash,
            event.created_at
        )

        if event.event_hash != expected_hash:

            return {
                "valid": False,
                "event_id": event.id,
                "reason": "Event contents have changed"
            }

        previous_hash = event.event_hash

    return {
        "valid": True,
        "total_events": len(events)
    }