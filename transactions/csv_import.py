from decimal import Decimal
import csv
import io
from .forms import TransactionForm
from .models import Transaction

FIELDS = ["date", "merchant", "description", "amount", "kind", "category"]
REQUIRED = {"date", "merchant", "amount", "kind"}
MAX_ROWS = 500

def key(row):
    return (str(row["date"]), row["merchant"].strip().casefold(),
            row["description"].strip().casefold(), str(row["amount"].quantize(Decimal("0.01"))),
            row["kind"])

def existing_keys(user):
    return {key(row) for row in Transaction.objects.filter(user=user).values(*FIELDS)}

def parse_csv(file, user):
    try:
        content = file.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content, newline=""), strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not REQUIRED.issubset(headers) or not set(headers).issubset(FIELDS):
            return [], ["Use these column names: date, merchant, description, amount, kind, category. Date, merchant, amount and kind are required."]
        seen = existing_keys(user)
        rows, errors = [], []
        for index, raw in enumerate(reader, 2):
            if index > MAX_ROWS + 1:
                return [], ["A file may contain at most 500 transactions."]
            if None in raw or any(value is None for value in raw.values()):
                errors.append(f"Row {index}: incorrect number of columns.")
                continue
            data = {name: (raw.get(name) or "").strip() for name in FIELDS}
            data["category"] = data["category"] or Transaction.Category.OTHER
            form = TransactionForm(data)
            if not form.is_valid():
                errors.append(f"Row {index}: " + "; ".join(f"{field}: {''.join(errs)}" for field, errs in form.errors.items()))
                continue
            row = form.cleaned_data
            fingerprint = key(row)
            duplicate = fingerprint in seen
            seen.add(fingerprint)
            serialized = {name: str(row[name]) for name in FIELDS}
            rows.append({"data": serialized, "duplicate": duplicate, "line": index})
        if not rows and not errors:
            errors.append("The file contains no transactions.")
        return rows, errors
    except (UnicodeDecodeError, csv.Error):
        return [], ["Invalid CSV. Save the file as UTF-8 with comma-separated columns."]
