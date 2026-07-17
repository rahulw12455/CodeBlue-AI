"""Billing business logic: payment summaries and payment-plan recommendations.

Framework-agnostic (no Streamlit). Operates on the bills DataFrame
produced by HealthcareRepository.get_bills().
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import pandas as pd


@dataclass(frozen=True)
class PaymentPlanOption:
    months: int
    monthly_payment: float
    recommended: bool


@dataclass(frozen=True)
class BillingSummary:
    invoice_count: int
    open_invoices: int
    total_billed: float
    insurance_paid: float
    patient_paid: float
    outstanding: float


def _outstanding_series(bills: pd.DataFrame) -> pd.Series:
    resp = bills["patient_responsibility"].astype(float)
    paid = bills["patient_paid"].astype(float)
    return (resp - paid).clip(lower=0)


def summarize_bills(bills: pd.DataFrame) -> BillingSummary:
    """Aggregate a member's bills into a payment summary."""
    if bills.empty:
        return BillingSummary(0, 0, 0.0, 0.0, 0.0, 0.0)
    outstanding = _outstanding_series(bills)
    return BillingSummary(
        invoice_count=len(bills),
        open_invoices=int((outstanding > 0).sum()),
        total_billed=float(bills["billed_amount"].astype(float).sum()),
        insurance_paid=float(bills["insurance_paid"].astype(float).sum()),
        patient_paid=float(bills["patient_paid"].astype(float).sum()),
        outstanding=float(outstanding.sum()),
    )


def recommend_payment_plan(
    outstanding: float, min_monthly: float = 25.0
) -> dict:
    """Recommend an interest-free installment plan for an outstanding balance.

    Tiers: < $100 pay in full; < $500 → 3 months; < $1,500 → 6 months;
    otherwise 12 months. Candidate options whose monthly payment would fall
    below `min_monthly` are dropped (except the shortest term).
    """
    outstanding = round(float(outstanding), 2)
    if outstanding <= 0:
        return {
            "needed": False,
            "pay_in_full": False,
            "recommended_months": 0,
            "monthly_payment": 0.0,
            "options": [],
            "message": "You have no outstanding balance. No payment plan needed.",
        }

    if outstanding < 100:
        return {
            "needed": True,
            "pay_in_full": True,
            "recommended_months": 1,
            "monthly_payment": outstanding,
            "options": [PaymentPlanOption(1, outstanding, True)],
            "message": (
                f"Your balance of ${outstanding:,.2f} is small — paying in full "
                "is recommended."
            ),
        }

    if outstanding < 500:
        rec = 3
    elif outstanding < 1500:
        rec = 6
    else:
        rec = 12

    options: List[PaymentPlanOption] = []
    for i, months in enumerate([3, 6, 12]):
        monthly = round(outstanding / months, 2)
        if monthly < min_monthly and i != 0:
            continue
        options.append(PaymentPlanOption(months, monthly, months == rec))

    if not any(o.recommended for o in options):
        first = options[0]
        options[0] = PaymentPlanOption(first.months, first.monthly_payment, True)
        rec = first.months

    return {
        "needed": True,
        "pay_in_full": False,
        "recommended_months": rec,
        "monthly_payment": round(outstanding / rec, 2),
        "options": options,
        "message": (
            f"Based on your ${outstanding:,.2f} balance, a {rec}-month "
            f"interest-free plan of about ${outstanding / rec:,.2f}/month is recommended."
        ),
    }
