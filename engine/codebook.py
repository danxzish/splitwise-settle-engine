"""The coding frame: what the LLM must extract from every post.

Built from the assignment's discovery questions + a first manual read of
~60 posts. Each enum value maps to a node of the metric decomposition
(see METRIC_NODE) so themes can be compared as *opportunities*, not just
counted as complaints.
"""
from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class GroupType(str, Enum):
    trip = "trip"
    flatmates = "flatmates"
    couple = "couple"
    colleagues = "colleagues"
    family = "family"
    friends_outings = "friends_outings"
    college_hostel = "college_hostel"
    unknown = "unknown"


class Stage(str, Enum):
    adding = "adding_expense"
    viewing = "viewing_balance"
    asking = "asking_for_money"
    paying = "paying"
    recording = "recording_payment"
    after = "after_settling"
    not_journey = "not_about_settling"


class Outcome(str, Enum):
    fast = "settled_within_days"
    slow = "settled_after_weeks"
    open = "still_open"
    written_off = "written_off_or_forgiven"
    unknown = "unknown"


class Driver(str, Enum):
    awkward_to_ask = "awkward_to_ask"                  # creditor won't ask: seems petty, hurts friendship
    small_amount = "small_amount_not_worth_it"
    waiting_to_batch = "waiting_to_batch"              # 'will settle at trip end / month end / net later'
    balance_doubt = "balance_doubt"                    # can't verify / doesn't trust / simplify-debts confusion
    disputed_split = "disputed_split"                  # disagree on fairness / who consumed what
    creditor_passive = "creditor_doesnt_chase"
    debtor_cashflow = "debtor_cashflow"
    forgot_low_salience = "forgot_low_salience"
    paid_not_recorded = "paid_outside_not_recorded"    # UPI/cash paid but app still shows due
    payment_handoff = "payment_handoff_friction"      # no UPI id/QR handy, switching apps
    member_not_on_app = "member_not_on_app"
    app_limits = "app_limits_or_paywall"
    app_bug = "app_bug_or_wrong_math"
    running_tab = "running_tab_by_design"              # flatmates/couples happily let it run
    debtor_avoidance = "debtor_avoids_or_ghosts"


class Enabler(str, Enum):
    pay_immediately = "pays_immediately_via_upi"
    clear_breakdown = "clear_itemised_breakdown"
    organiser = "one_organiser_collects"
    fixed_cycle = "fixed_cycle_or_routine"
    small_group = "small_trusted_group"
    group_norm = "group_norm_to_settle_fast"
    single_total = "one_final_number_per_person"


class Channel(str, Enum):
    in_app = "recorded_in_app"
    upi = "upi_direct"
    cash = "cash"
    netted = "netted_against_future"
    unknown = "unknown"


class Role(str, Enum):
    payer = "payer_who_is_owed"
    debtor = "person_who_owes"
    organiser = "organiser_or_treasurer"
    observer = "observer_or_general"


class Trust(str, Enum):
    trusts = "trusts_numbers"
    doubts = "doubts_numbers"
    na = "not_mentioned"


class Coded(BaseModel):
    id: str
    relevant: bool = Field(description="True only if it is about sharing costs / owing money within a group")
    group_type: GroupType
    stage: Stage
    outcome: Outcome
    drivers: List[Driver] = Field(description="Reasons the balance stays open or settles slowly; empty if none")
    enablers: List[Enabler] = Field(description="Things that made settling fast; empty if none")
    channel: Channel
    role: Role
    trust: Trust
    talk_outside_app: str = Field(description="What people say to each other outside the app about the money, <=20 words, '' if none")
    unmet_need: str = Field(description="The underlying need in the user's terms, <=15 words, '' if none")
    quote: str = Field(description="Shortest verbatim span (<=30 words) that justifies the drivers/enablers")
    confidence: float = Field(description="0-1, how sure the coding is given the text")


class Batch(BaseModel):
    items: List[Coded]


# --- link to the metric decomposition (Part 2) --------------------------------
# P(expense settled <=7d) = P(every share: aware & agrees) x P(decides to pay now)
#                           x P(pays) x P(payment recorded in app)
METRIC_NODE = {
    "balance_doubt": "Agree with the number",
    "disputed_split": "Agree with the number",
    "app_bug_or_wrong_math": "Agree with the number",
    "forgot_low_salience": "Notice the balance",
    "member_not_on_app": "Notice the balance",
    "awkward_to_ask": "Get asked / decide to pay now",
    "creditor_doesnt_chase": "Get asked / decide to pay now",
    "waiting_to_batch": "Get asked / decide to pay now",
    "small_amount_not_worth_it": "Get asked / decide to pay now",
    "running_tab_by_design": "Get asked / decide to pay now",
    "debtor_cashflow": "Able to pay",
    "debtor_avoids_or_ghosts": "Able to pay",
    "payment_handoff_friction": "Pay",
    "paid_outside_not_recorded": "Record the payment",
    "app_limits_or_paywall": "Expense gets added at all",
}

# How much a product change can move this driver *within the brief's
# constraints* (no nudges to debtors, no incentives, no payment changes).
# Hand-set, justified in docs/opportunity_scoring.md; edit in the app sidebar.
CONTROLLABILITY = {
    "balance_doubt": 0.9, "disputed_split": 0.6, "app_bug_or_wrong_math": 0.8,
    "forgot_low_salience": 0.3, "member_not_on_app": 0.4,
    "awkward_to_ask": 0.6, "creditor_doesnt_chase": 0.5, "waiting_to_batch": 0.7,
    "small_amount_not_worth_it": 0.4, "running_tab_by_design": 0.2,
    "debtor_cashflow": 0.1, "debtor_avoids_or_ghosts": 0.1,
    "payment_handoff_friction": 0.5, "paid_outside_not_recorded": 0.9,
    "app_limits_or_paywall": 0.3,
}
