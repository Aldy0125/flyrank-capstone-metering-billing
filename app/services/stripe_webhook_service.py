
"""
Stripe webhook verification service.

Responsibilities:
- Validate webhook configuration.
- Verify Stripe-Signature header.
- Preserve the original raw request body.
- Reject invalid signatures and payloads.
"""

from datetime import datetime, timezone

from stripe import (
    Event,
    SignatureVerificationError,
    StripeObject,
    Webhook,
)

from app.config.settings import settings


# ==========================================
# WEBHOOK EXCEPTIONS
# ==========================================

class StripeWebhookError(Exception):
    """Base exception for Stripe webhook errors."""


class StripeWebhookConfigurationError(StripeWebhookError):
    """Webhook signing secret is missing or invalid."""


class InvalidStripeWebhookSignatureError(StripeWebhookError):
    """Webhook signature is missing or invalid."""


class InvalidStripeWebhookPayloadError(StripeWebhookError):
    """Webhook payload is empty or malformed."""


# ==========================================
# SIGNATURE VERIFICATION
# ==========================================

def verify_stripe_webhook(
    *,
    payload: bytes,
    signature_header: str | None,
) -> Event:
    """
    Verify and construct a Stripe webhook event.

    Important:
    - The original raw HTTP request body must be provided.
    - The Stripe-Signature header must be provided.
    - The webhook signing secret must be valid.
    - No event processing occurs in this function.

    Returns:
        Verified Stripe Event object.

    Raises:
        StripeWebhookConfigurationError:
            Missing or placeholder webhook secret.

        InvalidStripeWebhookSignatureError:
            Missing or invalid Stripe signature.

        InvalidStripeWebhookPayloadError:
            Empty, malformed, or incomplete event payload.
    """

    # 1. Validate raw payload.
    if not isinstance(payload, bytes) or not payload:
        raise InvalidStripeWebhookPayloadError(
            "Webhook payload must be non-empty raw bytes."
        )

    # 2. Validate webhook signing secret.
    configured_secret = settings.stripe_webhook_secret

    if configured_secret is None:
        raise StripeWebhookConfigurationError(
            "STRIPE_WEBHOOK_SECRET is not configured."
        )

    webhook_secret = (
        configured_secret.get_secret_value()
    )

    if (
        not webhook_secret.startswith("whsec_")
        or "replace_with" in webhook_secret.lower()
    ):
        raise StripeWebhookConfigurationError(
            "STRIPE_WEBHOOK_SECRET is invalid or still a placeholder."
        )

    # 3. Validate signature header.
    if (
        not isinstance(signature_header, str)
        or not signature_header.strip()
    ):
        raise InvalidStripeWebhookSignatureError(
            "Stripe-Signature header is missing."
        )

    # 4. Verify signature and construct event.
    try:
        event = Webhook.construct_event(
            payload=payload,
            sig_header=signature_header,
            secret=webhook_secret,
        )

    except SignatureVerificationError as exc:
        raise InvalidStripeWebhookSignatureError(
            "Stripe webhook signature verification failed."
        ) from exc

    # The SDK may raise TypeError or AttributeError when signed JSON
    # is not a snapshot event object (for example, a list or null).
    except (ValueError, TypeError, AttributeError) as exc:
        raise InvalidStripeWebhookPayloadError(
            "Stripe webhook payload is invalid."
        ) from exc

    # 5. Validate the fields required before registering or processing events.
    event_id = getattr(event, "id", None)
    event_type = getattr(event, "type", None)
    created = getattr(event, "created", None)
    data = getattr(event, "data", None)
    obj = getattr(data, "object", None)

    if (
        not isinstance(event_id, str)
        or not event_id.strip()
        or not isinstance(event_type, str)
        or not event_type.strip()
        or type(created) is not int
        or created < 0
        or not isinstance(obj, (StripeObject, dict))
    ):
        raise InvalidStripeWebhookPayloadError(
            "Stripe webhook event is missing or has invalid required fields."
        )

    # The synchronization service converts this timestamp to a datetime.
    try:
        datetime.fromtimestamp(created, tz=timezone.utc)
    except (ValueError, OverflowError, OSError) as exc:
        raise InvalidStripeWebhookPayloadError(
            "Stripe webhook event timestamp is out of range."
        ) from exc

    return event
