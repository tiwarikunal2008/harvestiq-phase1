import json
import re
from pathlib import Path
import pandas as pd

UNIT_TO_QUINTAL = {
    "quintal": 1.0,
    "qtl": 1.0,
    "kg": 0.01,
    "man": 0.2,
    "maund": 0.2,
}

PII_COLUMNS = {"party_name", "mobile", "phone", "address", "farmer_name", "aadhaar", "aadhar", "pan", "email"}
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{8,}\d)(?!\d)")


def sanitize_log_message(message: str) -> str:
    return PHONE_PATTERN.sub("[REDACTED]", str(message))


def standardize_quantity_to_quintal(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    unit_clean = out["UNIT"].astype(str).str.strip().str.lower()
    multiplier = unit_clean.map(UNIT_TO_QUINTAL)
    if multiplier.isna().any():
        bad_units = sorted(unit_clean[multiplier.isna()].unique().tolist())
        raise ValueError(sanitize_log_message(f"Unsupported units found: {bad_units}"))

    qty_num = pd.to_numeric(out["QTY"], errors="coerce")
    if qty_num.isna().any():
        bad_count = int(qty_num.isna().sum())
        raise ValueError(f"Non-numeric QTY values found in {bad_count} rows.")

    out["quantity_quintal"] = qty_num * multiplier
    out["quantity_unit"] = "quintal"
    return out


def anonymize_farmers(df: pd.DataFrame, mapping_path: str | None = None) -> pd.DataFrame:
    out = df.copy()
    if "PARTY_CODE" in out.columns:
        source_key = out["PARTY_CODE"]
    elif "PARTY_NAME" in out.columns:
        source_key = out["PARTY_NAME"]
    else:
        raise KeyError("Expected PARTY_CODE or PARTY_NAME column for farmer anonymization.")

    keys = source_key.fillna("UNKNOWN").astype(str).str.strip()

    code_map: dict[str, str] = {}
    if mapping_path and Path(mapping_path).exists():
        code_map = json.loads(Path(mapping_path).read_text(encoding="utf-8"))

    next_idx = len(code_map) + 1
    for key in sorted(keys.unique().tolist()):
        if key not in code_map:
            code_map[key] = f"F{next_idx:03d}"
            next_idx += 1

    if mapping_path:
        Path(mapping_path).parent.mkdir(parents=True, exist_ok=True)
        Path(mapping_path).write_text(json.dumps(code_map, indent=2), encoding="utf-8")

    out["farmer_code"] = keys.map(code_map)
    drop_cols = [c for c in out.columns if c.strip().lower() in PII_COLUMNS]
    return out.drop(columns=drop_cols, errors="ignore")


def run_task4(input_csv: str, output_parquet: str, mapping_path: str | None = None) -> None:
    df = pd.read_csv(input_csv)
    df = standardize_quantity_to_quintal(df)
    df = anonymize_farmers(df, mapping_path=mapping_path)
    Path(output_parquet).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_parquet, index=False)
    print(sanitize_log_message(f"Saved {len(df)} rows in quintal with farmer_code."))
