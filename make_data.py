"""Regenerate the synthetic fixtures (seeded, no real or personal data)."""
import csv
import datetime
import pathlib
import random

HERE = pathlib.Path(__file__).parent

DOCS = {
    "doc_01.txt": "INVOICE #1001\nBill to: Northwind Traders\n20 x office chairs @ 85.00\nAmount due: 1700.00\nPayment due within 30 days.",
    "doc_02.txt": "SERVICE AGREEMENT\nThis Agreement is made between Acme Ltd (Provider) and Globex (Client). The Provider shall deliver monthly maintenance. Term: 12 months. Either party may terminate with 60 days notice. Invoices are issued monthly.",
    "doc_03.txt": "Team lunch is on Friday at 1pm. Please reply with your food preference by Wednesday.",
    "doc_04.txt": "Tax Invoice\nRef: INV-2207\nCloud hosting, November\nSubtotal 420.00\nTax 75.60\nTotal payable 495.60\nPlease remit by 15 December.",
    "doc_05.txt": "NON-DISCLOSURE AGREEMENT\nThe parties agree to keep confidential all information exchanged. This obligation survives for three years. Signed by authorised representatives of Initech and Umbrella Co.",
    "doc_06.txt": "Meeting notes: we discussed why last month's invoice was late and agreed to review the contract renewal next quarter. No action yet.",
    "doc_07.txt": "Statement of charges\nConsulting, 14 hours at 120.00 = 1680.00\nKindly pay this amount to the account on file within 14 days.",
    "doc_08.txt": "LEASE CONTRACT\nThe Lessor hereby lets to the Lessee the premises at Unit 4 for a period of 24 months at a monthly rent. The Lessee shall not sublet without written consent.",
    "doc_09.txt": "Product brochure: our new standing desk adjusts from 70 to 120 cm and ships in two colours.",
    "doc_10.txt": "INVOICE\nNo. 58\nPrinting of 500 flyers: 90.00\nBalance due: 90.00",
}


def main():
    inbox = HERE / "fixtures" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    for name, text in DOCS.items():
        (inbox / name).write_text(text + "\n", encoding="utf-8", newline="\n")

    rng = random.Random(42)
    price = {"Furniture": 180, "Electronics": 320, "Stationery": 12, "Software": 95}
    with open(HERE / "sales.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow("order_id date year region category channel units unit_price discount revenue".split())
        for i in range(1, 801):
            day = datetime.date(2024, 1, 1) + datetime.timedelta(days=rng.randrange(731))
            region = rng.choices(["North", "South", "East", "West"], [2, 4, 2, 2])[0]
            cat = rng.choice(list(price))
            channel = rng.choices(["online", "retail", "partner"], [5, 3, 2])[0]
            units = rng.randint(1, 10)
            unit = round(price[cat] * rng.uniform(.8, 1.2), 2)
            disc = rng.choice([0, 0.05, 0.1, 0.2, 0.25])
            w.writerow([i, day, day.year, region, cat, channel, units, unit, disc,
                        round(units * unit * (1 - disc), 2)])

    rng = random.Random(7)
    (HERE / "logs").mkdir(exist_ok=True)
    lines = []
    for i in range(300):
        svc = rng.choice(["auth", "billing", "search"])
        level = rng.choices(["INFO", "WARN", "ERROR"],
                            [7, 2, 4 if svc == "billing" else 1])[0]
        lines.append(f"2026-12-01T{i // 60:02d}:{i % 60:02d}:00Z {level} {svc} request {i}")
    (HERE / "logs" / "app.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
