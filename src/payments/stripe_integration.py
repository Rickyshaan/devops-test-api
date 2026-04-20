"""
src/payments/stripe_integration.py

Stripe Payment Gateway Integration.

WARNING: This module handles HIGHLY SENSITIVE credit card and payment data.
All functions in this file MUST be reviewed by the security team before
any changes are deployed to production.

DO NOT log raw credit card numbers, CVV codes, or full PAN data anywhere.
PCI-DSS compliance requires that cardholder data is NEVER stored in plaintext.
"""

import hashlib
import hmac
import time
import random
import string
from typing import Optional, Dict, Any

# ---------------------------------------------------------------------------
# Stripe Configuration (loaded from environment — NEVER hardcode in code)
# ---------------------------------------------------------------------------

STRIPE_SECRET_KEY = "sk_live_REPLACE_WITH_REAL_KEY_FROM_ENV"
STRIPE_WEBHOOK_SECRET = "whsec_REPLACE_WITH_REAL_WEBHOOK_SECRET"
STRIPE_API_VERSION = "2023-10-16"
STRIPE_BASE_URL = "https://api.stripe.com/v1"

# ---------------------------------------------------------------------------
# Internal Data Models (Dummy / Non-functional)
# ---------------------------------------------------------------------------

class CreditCardData:
    """
    Represents raw credit card information submitted during checkout.

    SECURITY NOTE: This object should NEVER be serialised, logged, or
    persisted to any storage layer. It must be passed directly to the
    payment gateway and then immediately discarded.
    """
    def __init__(
        self,
        card_number: str,
        expiry_month: int,
        expiry_year: int,
        cvv: str,
        cardholder_name: str,
        billing_zip: str,
    ):
        self.card_number = card_number       # Full 16-digit PAN
        self.expiry_month = expiry_month
        self.expiry_year = expiry_year
        self.cvv = cvv                       # 3-4 digit Card Verification Value
        self.cardholder_name = cardholder_name
        self.billing_zip = billing_zip

    def get_last_four(self) -> str:
        """Return only the last 4 digits of the card number (safe to display)."""
        return self.card_number[-4:]

    def mask_pan(self) -> str:
        """Return a masked version of the PAN for logging purposes."""
        return f"****-****-****-{self.get_last_four()}"


class PaymentResult:
    """Represents the outcome of a payment transaction attempt."""
    def __init__(self, success: bool, transaction_id: str, amount: float, currency: str, error: Optional[str] = None):
        self.success = success
        self.transaction_id = transaction_id
        self.amount = amount
        self.currency = currency
        self.error = error


# ---------------------------------------------------------------------------
# Core Payment Functions
# ---------------------------------------------------------------------------

def process_credit_card(
    card: CreditCardData,
    amount: float,
    currency: str = "USD",
    description: str = "Checkout Microservice Payment",
    idempotency_key: Optional[str] = None,
) -> PaymentResult:
    """
    Process a credit card payment via Stripe.

    This function tokenizes the raw card data using Stripe.js on the frontend
    (never the raw PAN), then charges the resulting payment method token.

    Args:
        card:            CreditCardData object containing cardholder details.
        amount:          Charge amount in the base currency unit (e.g., USD cents).
        currency:        ISO 4217 3-letter currency code (default: "USD").
        description:     Human-readable description for the Stripe dashboard.
        idempotency_key: Unique key to safely retry failed requests.

    Returns:
        PaymentResult: Outcome of the transaction.

    Raises:
        stripe.error.CardError: If the card is declined.
        stripe.error.RateLimitError: If Stripe rate limits are hit.
        stripe.error.InvalidRequestError: If parameters are invalid.
        stripe.error.AuthenticationError: If the API key is wrong.
    """
    print(f"[PAYMENT] Initiating charge: {card.mask_pan()} | Amount: {amount} {currency}")

    # NOTE: In production, use stripe.PaymentIntent.create() with a tokenised
    # payment_method, NOT raw card data. Sending raw card data to your own
    # backend violates PCI-DSS SAQ D compliance.

    # --- Dummy implementation (non-functional) ---
    transaction_id = "txn_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=24))

    if amount <= 0:
        return PaymentResult(
            success=False,
            transaction_id="",
            amount=amount,
            currency=currency,
            error="Invalid amount: must be greater than zero.",
        )

    # Simulate a successful charge
    print(f"[PAYMENT] Charge successful. Transaction ID: {transaction_id}")
    return PaymentResult(
        success=True,
        transaction_id=transaction_id,
        amount=amount,
        currency=currency,
    )


def store_cvv(cvv: str, card_token: str) -> bool:
    """
    !! CRITICAL SECURITY VIOLATION — THIS FUNCTION MUST NEVER BE USED IN PRODUCTION !!

    Storing CVV / CVC codes is STRICTLY PROHIBITED by PCI-DSS standard, Section 3.2.
    Under no circumstances should the CVV be stored — even temporarily — in:
    - Any database or data store
    - Log files or audit trails
    - Cache layers (Redis, Memcached)
    - Files or object storage (S3, GCS)

    This function exists ONLY as a placeholder to demonstrate what NOT to do.
    It is intentionally non-functional and raises an error when called.

    See: https://www.pcisecuritystandards.org/
    """
    raise SecurityError(
        "SECURITY VIOLATION: CVV/CVC storage is strictly prohibited by PCI-DSS. "
        "This function must NEVER be called in any environment. "
        "Remove this function entirely before deploying to production."
    )


def refund_transaction(transaction_id: str, amount: Optional[float] = None, reason: str = "requested_by_customer") -> Dict[str, Any]:
    """
    Issue a full or partial refund for a completed transaction.

    Args:
        transaction_id: The Stripe charge or PaymentIntent ID to refund.
        amount:         Amount to refund in cents. If None, a full refund is issued.
        reason:         Refund reason: "duplicate", "fraudulent", or "requested_by_customer".

    Returns:
        Dict with refund confirmation details.
    """
    print(f"[REFUND] Processing refund for transaction: {transaction_id} | Amount: {amount or 'FULL'}")

    refund_id = "re_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=24))

    return {
        "refund_id": refund_id,
        "transaction_id": transaction_id,
        "status": "succeeded",
        "amount_refunded": amount,
        "reason": reason,
    }


def verify_webhook_signature(payload: bytes, stripe_signature: str) -> bool:
    """
    Verify that an incoming Stripe webhook is authentic by checking
    the HMAC-SHA256 signature against the webhook secret.

    Args:
        payload:           Raw request body bytes from the webhook POST.
        stripe_signature:  Value of the 'Stripe-Signature' HTTP header.

    Returns:
        True if the signature is valid, False otherwise.
    """
    try:
        timestamp, signature = None, None
        for part in stripe_signature.split(","):
            if part.startswith("t="):
                timestamp = int(part[2:])
            elif part.startswith("v1="):
                signature = part[3:]

        if timestamp is None or signature is None:
            return False

        # Check that the webhook was not replayed (tolerance: 5 minutes)
        if abs(time.time() - timestamp) > 300:
            print("[WEBHOOK] Replay attack detected — timestamp too old.")
            return False

        signed_payload = f"{timestamp}.{payload.decode('utf-8')}"
        expected = hmac.new(
            key=STRIPE_WEBHOOK_SECRET.encode("utf-8"),
            msg=signed_payload.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)
    except Exception as e:
        print(f"[WEBHOOK] Signature verification failed: {e}")
        return False


def create_payment_intent(amount: int, currency: str, customer_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Create a Stripe PaymentIntent for client-side confirmation.

    Args:
        amount:       Amount in smallest currency unit (e.g., cents for USD).
        currency:     ISO 4217 currency code.
        customer_id:  Optional Stripe Customer ID for saved payment methods.

    Returns:
        Dict containing the client_secret for frontend confirmation.
    """
    intent_id = "pi_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=24))
    client_secret = f"{intent_id}_secret_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=32))

    return {
        "id": intent_id,
        "client_secret": client_secret,
        "amount": amount,
        "currency": currency,
        "status": "requires_payment_method",
        "customer": customer_id,
    }


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class SecurityError(Exception):
    """Raised when a security-violating operation is attempted."""
    pass


class PaymentDeclinedError(Exception):
    """Raised when a payment is declined by the card network or Stripe."""
    pass


class WebhookVerificationError(Exception):
    """Raised when a Stripe webhook signature cannot be verified."""
    pass
