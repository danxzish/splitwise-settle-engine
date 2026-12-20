"""Structured outputs for the Trip Close-out MVP."""
from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class SplitType(str, Enum):
    equal = "equal"            # split equally among participants
    exact = "exact"            # explicit amount per participant in `shares`
    shares = "shares"          # weights per participant in `shares` (e.g. 2 nights vs 1)


class Share(BaseModel):
    person: str
    value: float = Field(description="Exact rupees for split_type=exact, weight for split_type=shares")


class Expense(BaseModel):
    ref: str = Field(description="E1, E2 ... in input order")
    description: str
    amount: float = Field(description="Total in rupees. If the user gave an approximate amount, use it and flag it")
    paid_by: str = Field(description="Canonical name of the person who paid")
    participants: List[str] = Field(description="Canonical names who share this expense")
    split_type: SplitType
    shares: List[Share] = Field(description="Only for exact/shares splits, else empty")
    source_text: str = Field(description="Verbatim fragment of the input this came from")
    approximate: bool = Field(description="True if the amount was described as rough (~, approx, around, lagbhag)")


class Payment(BaseModel):
    ref: str = Field(description="P1, P2 ...")
    from_person: str
    to_person: str
    amount: float
    source_text: str


class Question(BaseModel):
    about: str = Field(description="Expense/payment ref or 'people'")
    question: str = Field(description="One short question the organiser must answer")
    why_it_matters: str
    default_assumption: str = Field(description="What the sheet assumes until answered")


class Parsed(BaseModel):
    people: List[str] = Field(description="Canonical names, nicknames merged")
    name_merges: List[str] = Field(description="e.g. 'Rahul = Rahul B = RB'")
    currency_note: str
    expenses: List[Expense]
    payments_already_made: List[Payment]
    questions: List[Question]
    ignored_text: List[str] = Field(description="Input fragments that were not expenses or payments")


class CardLine(BaseModel):
    text: str = Field(description="One line of the personal breakdown, plain language, no new numbers")


class PersonCard(BaseModel):
    person: str
    headline: str = Field(description="e.g. 'You owe Priya ₹2,340' or 'You are owed ₹4,100' or 'You are square'")
    why: List[CardLine] = Field(description="Itemised reasons using ONLY numbers from the ledger facts")
    likely_doubt: str = Field(description="The one thing this person is most likely to question, and the answer")


class Cards(BaseModel):
    group_message: str = Field(description="Neutral, blame-free message the organiser can paste in the group; <=90 words; no names singled out")
    cards: List[PersonCard]
