
import csv
from pathlib import Path

# Find the CSV file in the same folder as this Python file
CSV_FILE = Path(__file__).parent / "hopcoms_prices.csv"


def load_prices():
    if not CSV_FILE.exists():
        print("ERROR: hopcoms_prices.csv was not found.")
        return

    with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = [
            "record_date",
            "source",
            "location",
            "produce_code",
            "crop_name_kn",
            "crop_name_en",
            "karidi_price",
            "market_price",
        ]

        if not reader.fieldnames or not all(
            column in reader.fieldnames for column in required_columns
        ):
            print("ERROR: CSV column headings are missing or incorrect.")
            print("Found headings:", reader.fieldnames)
            return

        rows = list(reader)

    print("\nSMARTFARM CONNECT - PRICE DATA CHECK")
    print("-" * 40)
    print("CSV file:", CSV_FILE.name)
    print("Total records:", len(rows))

    errors = []

    for line_number, row in enumerate(rows, start=2):
        try:
            float(row["karidi_price"])
            float(row["market_price"])

            if not row["produce_code"].strip():
                errors.append(f"Row {line_number}: missing produce code")

            if not row["record_date"].strip():
                errors.append(f"Row {line_number}: missing date")

        except (ValueError, TypeError):
            errors.append(f"Row {line_number}: invalid price value")

    if errors:
        print("\nProblems found:")
        for error in errors:
            print("-", error)
    else:
        print("Price values: valid numeric values")
        print("Required fields: present")
        print("\nFirst five records:")

        for row in rows[:5]:
            print(
                f"Code: {row['produce_code']} | "
                f"Karidi: {row['karidi_price']} | "
                f"Market: {row['market_price']}"
            )

        print("\nData check completed successfully.")


if __name__ == "__main__":
    load_prices()
