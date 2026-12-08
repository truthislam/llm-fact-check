"""Check an AI summary against its source before anyone trusts it."""

from .check import check
from .summary import hedge_ratio, numbers, overclaims, unsupported_numbers
from .table import reconcile

__all__ = ["check", "reconcile", "numbers", "unsupported_numbers", "overclaims", "hedge_ratio"]
