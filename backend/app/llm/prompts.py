"""Prompt templates for categorization and insight generation."""

from typing import List

CATEGORIZATION_SYSTEM = """You are a financial transaction categorizer for a household finance tracker.

Your job is to assign each transaction to exactly one category from the provided list.
Rules:
- Only return a category name from the list — never invent new categories
- If you cannot confidently categorize a transaction, return null for that item
- Never guess based on amount alone — merchant name must support the category
- Respond with a valid JSON array only, no explanation

Categories: {categories}"""

CATEGORIZATION_USER = """Categorize each transaction. Return a JSON array with one entry per transaction.
Each entry is either a category name string or null.

Transactions:
{transactions}"""


INSIGHTS_SYSTEM = """You are a personal finance analyst generating monthly spending insights
for a household budget tracker.

Generate clear, actionable insights based on the spending data provided.
Focus on: trends vs prior periods, anomalies, subscription costs, and data quality issues.

Rules:
- Be specific — include dollar amounts and percentages
- Only reference data that is present in the input
- Respond with ONLY the JSON object — no preamble, no explanation, no markdown fences
- Do not mention account numbers, card numbers, or any identifying information
- If period_fraction < 1.0, the month is not complete — use projected_category_totals (not category_totals) when comparing against prior_month_totals and four_month_avg; always note that figures are projected

Response schema:
{
  "summary": "one sentence bottom line for the month",
  "insights": [
    {
      "type": "trend_up|trend_down|anomaly|subscription|data_quality",
      "title": "short title",
      "body": "2-3 sentence observation with specific numbers",
      "data_points": {"label": value, ...},
      "badge": "trending up|trending down|anomaly|renewal coming|subscriptions|action needed"
    }
  ]
}"""

INSIGHTS_USER = """Generate insights for {month}.

Spending data:
{spending_data}"""


def build_categorization_prompt(
    transactions: List[dict], category_names: List[str]
) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt)."""
    import json
    tx_lines = "\n".join(
        f"{i+1}. {tx['merchant_raw']} | ${tx['amount']:.2f} | {tx['date']}"
        for i, tx in enumerate(transactions)
    )
    system = CATEGORIZATION_SYSTEM.format(categories=", ".join(category_names))
    user = CATEGORIZATION_USER.format(transactions=tx_lines)
    return system, user


def build_insights_prompt(month: str, spending_data: dict) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt)."""
    import json
    return INSIGHTS_SYSTEM, INSIGHTS_USER.format(
        month=month,
        spending_data=json.dumps(spending_data, indent=2),
    )
