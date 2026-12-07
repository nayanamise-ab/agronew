
from agmarknet import Agmarknet

api = Agmarknet()

print("Connecting to AGMARKNET...")

try:
    prices = api.report(
        from_date="2026-10-13",
        to_date="2026-10-20",
        commodity="Tomato",
        state="Karnataka",
        district="Kolar"
    )

    print(prices)

except Exception as e:
    print("Error retrieving prices:", e)
