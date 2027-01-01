import uuid
from unittest.mock import Mock

import pytest

from app.services import stripe_checkout_service as service


@pytest.fixture
def checkout_settings(monkeypatch):
    monkeypatch.setattr(service.settings, "stripe_pro_price_id", "price_test")
    monkeypatch.setattr(
        service.settings, "stripe_checkout_success_url",
        "http://localhost:8000/docs?session_id={CHECKOUT_SESSION_ID}",
    )
    monkeypatch.setattr(
        service.settings, "stripe_checkout_cancel_url", "http://localhost:8000/docs",
    )


@pytest.mark.parametrize("field", ["success", "cancel"])
@pytest.mark.parametrize("invalid_url", [
    "http://[bad",
    "http://:8080",
    "http://localhost:abc",
    "http://localhost:65536",
    "http://localhost:0",
    "http://user:pass@localhost",
    "http://local host",
    "http://local\thost",
    "http://localhost\\path",
])
def test_invalid_return_url_is_rejected_before_side_effects(
    checkout_settings, monkeypatch, field, invalid_url,
):
    if field == "success":
        invalid_url += "?session_id={CHECKOUT_SESSION_ID}"
    monkeypatch.setattr(
        service.settings, f"stripe_checkout_{field}_url", invalid_url,
    )

    db = Mock()
    validate_tenant = Mock(side_effect=AssertionError("No database operations expected"))
    customer = Mock(side_effect=AssertionError("No Stripe customer expected"))
    stripe = Mock(side_effect=AssertionError("No Stripe call expected"))
    monkeypatch.setattr(service, "_validate_upgrade_eligibility", validate_tenant)
    monkeypatch.setattr(service, "get_or_create_stripe_customer", customer)
    monkeypatch.setattr(service, "get_stripe_client", stripe)

    with pytest.raises(service.StripeCheckoutConfigurationError, match=f"{field}_url"):
        service.create_pro_checkout_session(db, tenant_id=uuid.uuid4())
    db.in_transaction.assert_not_called()
    validate_tenant.assert_not_called()
    customer.assert_not_called()
    stripe.assert_not_called()


@pytest.mark.parametrize("origin", [
    "http://localhost:8000", "http://127.0.0.1:8000", "http://[::1]:8000",
    "https://example.test",
])
def test_valid_return_urls_still_accepted(checkout_settings, monkeypatch, origin):
    monkeypatch.setattr(
        service.settings, "stripe_checkout_success_url",
        origin + "/done?session_id={CHECKOUT_SESSION_ID}",
    )
    monkeypatch.setattr(service.settings, "stripe_checkout_cancel_url", origin + "/cancel")
    service._validate_checkout_configuration()


def test_success_url_still_requires_session_placeholder(checkout_settings, monkeypatch):
    monkeypatch.setattr(service.settings, "stripe_checkout_success_url", "https://example.test/done")
    with pytest.raises(service.StripeCheckoutConfigurationError, match="CHECKOUT_SESSION_ID"):
        service._validate_checkout_configuration()
