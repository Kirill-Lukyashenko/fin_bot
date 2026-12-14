from database import get_connection
from money import from_minor_units
from datetime import date

connection = get_connection()

start_date = date(2026, 11, 1)
end_date = date(2026, 11, 30)

sum = 0

rows = connection.execute(
    """
    SELECT
        category,
        SUM(amount_minor) as total_amount
    FROM transactions
    WHERE
        action_date >= ?
    AND
        action_date <= ?
    AND
        operation = "Расход"
    GROUP BY category
    """,
    (
        start_date.isoformat(),
        end_date.isoformat(),
    )
).fetchall()

for row in rows:

    expense = from_minor_units(row["total_amount"])

    print(f"{row["category"]} {expense} KZT")

