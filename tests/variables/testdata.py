"""Dane testowe przypadków FT-01..FT-15 (wartości z tabel przypadków testowych, Etap 2)."""

FT01_VEHICLE = {"year": "2018", "make": "Skoda", "model": "Octavia", "plate": "DW FT001"}

FT02_BASE = {"year": "2018", "make": "Skoda", "model": "Fabia", "plate": "DW FT002"}
FT02_PURCHASE_DATE = "05/10/2024"
FT02_SOLD_DATE = "05/01/2024"

FT03_PLATE = "DW FT003"
FT03_EDITED_YEAR = "2019"
FT03_EDITED_MODEL = "Octavia Combi"

FT04_PLATE = "DW FT004"
FT04_BASE = {"odometer": "10000", "fuel": "45.5", "cost": "275.30"}

FT05_PLATE = "DW FT005"
FT05_RECORDS = [
    # (data ISO, przebieg, paliwo, koszt, pełne, pominięte, oczekiwane zużycie)
    ("2026-11-01", "10000", "40", "240.00", True, False, "---"),
    ("2026-11-08", "10300", "20", "120.00", False, False, "---"),
    ("2026-11-15", "10600", "25", "150.00", True, False, "7.50"),
    ("2026-11-22", "11000", "30", "180.00", True, True, "---"),
    ("2026-11-29", "11400", "28", "168.00", True, False, "7.00"),
]
FT05_EXPECTED_AVERAGE = "7.30"
FT05_EXPECTED_TOTAL_DISTANCE = "1400"
FT05_EXPECTED_TOTAL_FUEL = "143.00"
FT05_EXPECTED_LAST_ODOMETER = "11,400"

FT06_PLATE = "DW FT006"
FT06_CURRENT_ODOMETER = "10600"
FT06_EXPECTED_COUNTERS = {"Past Due": "1", "Very Urgent": "2", "Urgent": "2", "Not Urgent": "1"}

FT07_PLATE = "DW FT007"

FT08_PLATE = "DW FT008"
FT08_CURRENT_ODOMETER = "10600"

FT09_PLATE = "DW FT009"
FT09_CURRENT_ODOMETER = "19980"
FT09_REMINDER = "Wymiana oleju"
FT09_REMINDER_DUE = "20000"
FT09_INTERVAL_OPTION = "TenThousandMiles"
FT09_SERVICE_ODOMETER = "19990"
FT09_SERVICE_COST = "350.00"
FT09_EXPECTED_NEXT_DUE = "29990"

FT10_PLATE = "DW FT010"
FT10_TASK = "Wymiana klocków hamulcowych"
FT10_COST = "420.00"
FT10_DONE_ODOMETER = "12500"

FT11_PLATE = "DW FT011"
FT11_NOTE1 = {"description": "Wymiana opon zimowych – Dębica", "text": "Opony Dębica Frigo 205/55 R16"}
FT11_NOTE2 = {"description": "Myjnia & woskowanie", "text": 'Program "Premium"'}

WRONG_PASSWORD_CONFIRMATION = "Test1234?"
UNKNOWN_USER = "nieznany"
WRONG_PASSWORD = "wrong-pass"

FT14_PLATE = "DW FT014"
FT14_ODOMETER = "15000"
FT14_FUEL = "40"
FT14_COST = "260"
FT14_NOTES = "Dodano przez API"

FT15_PLATE = "DW FT015"
FT15_VALID_BODY = {"description": "Test", "metric": "Odometer", "dueOdometer": "20000"}
FT15_BODY_NO_DESCRIPTION = {"metric": "Odometer", "dueOdometer": "20000"}
FT15_BODY_UNKNOWN_METRIC = {"description": "Test", "metric": "Monthly", "dueOdometer": "20000"}
FT15_BODY_DATE_WITHOUT_DATE = {"description": "Test", "metric": "Date"}
FT15_BODY_TEXT_ODOMETER = {"description": "Test", "metric": "Odometer", "dueOdometer": "abc"}
FT15_BODY_BOTH_WITHOUT_ODOMETER = {"description": "Test", "metric": "Both", "dueDate": "2027-01-01"}
