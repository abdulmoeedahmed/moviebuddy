"""A stand-in for a mobile-wallet payment gateway (Easypaisa, JazzCash, ...).

Until MovieBuddy has a merchant account, checkout talks to this class instead
of a real gateway. It behaves like one - it checks the wallet number, can
decline, and issues a transaction ID - but no money moves.

Test numbers (any valid 03XXXXXXXXX number is approved, except):
    ...0000  declined: insufficient balance
    ...1111  declined: the customer rejected the request on their phone
"""

import hashlib
import re
from dataclasses import dataclass

WALLET_NUMBER = re.compile(r"^03\d{9}$")

# Transaction ID prefix per wallet, so receipts look like each provider's
TXN_PREFIX = {"easypaisa": "EP", "jazzcash": "JC", "nayapay": "NP", "sadapay": "SP"}

DECLINES = {
    "0000": "Insufficient balance in this wallet.",
    "1111": "The payment request was declined on the phone.",
}


@dataclass(frozen=True)
class PaymentResult:
    approved: bool
    transaction_id: str | None = None
    reason: str | None = None


class DemoWalletGateway:
    """Simulated wallet gateway: same inputs and outcomes as a real one."""

    @staticmethod
    def transaction_id(method: str, booking_ref: str) -> str | None:
        """Stable ID for a paid booking, so the receipt reads the same every time."""
        prefix = TXN_PREFIX.get(method)
        if prefix is None:
            return None
        digest = hashlib.sha256(f"{method}:{booking_ref}".encode()).hexdigest()
        return prefix + str(int(digest[:15], 16)).zfill(12)[-12:]

    def charge(self, method: str, wallet_number: str, amount, booking_ref: str) -> PaymentResult:
        if not WALLET_NUMBER.match(wallet_number):
            return PaymentResult(False, reason="Enter an 11-digit mobile number starting with 03.")
        reason = DECLINES.get(wallet_number[-4:])
        if reason:
            return PaymentResult(False, reason=reason)
        return PaymentResult(True, transaction_id=self.transaction_id(method, booking_ref))
