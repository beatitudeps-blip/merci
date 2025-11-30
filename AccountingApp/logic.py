import csv
import codecs
from collections import defaultdict
from datetime import datetime

# Fooding Journal CSV Columns (0-indexed based on user spec, but we need to match their system)
# User said: "全9列"
# "店舗CD","店舗名","年月","日","行Ｎｏ","勘定科目","詳細行Ｎｏ","詳細項目","実績額"
FJ_HEADER = ["店舗CD", "店舗名", "年月", "日", "行Ｎｏ", "勘定科目", "詳細行Ｎｏ", "詳細項目", "実績額"]

def read_csv_sjis(filepath):
    """Reads a Shift-JIS CSV file and returns a list of rows."""
    rows = []
    try:
        with codecs.open(filepath, "r", "cp932") as f:
            reader = csv.reader(f)
            for row in reader:
                if row: # Skip empty rows
                    rows.append(row)
    except Exception as e:
        raise RuntimeError(f"Failed to read {filepath}: {e}")
    return rows

from config import ROW_NO_MAPPING

def deduplicate_data(yayoi_path, infomart_path):
    """
    Reads Yayoi and Infomart data and returns deduplicated Yayoi rows.
    """
    yayoi_rows = read_csv_sjis(yayoi_path)
    
    infomart_rows = []
    if infomart_path:
        infomart_rows = read_csv_sjis(infomart_path)

    # 1. Deduplication
    # Create a set of tuples for Infomart rows for fast lookup
    infomart_set = set(tuple(row) for row in infomart_rows)
    
    deduplicated_yayoi = []
    duplicates_count = 0
    
    for row in yayoi_rows:
        if tuple(row) in infomart_set:
            duplicates_count += 1
        else:
            deduplicated_yayoi.append(row)
            
    return deduplicated_yayoi, duplicates_count

def aggregate_data(deduplicated_rows, mapping_config):
    """
    Aggregates deduplicated rows based on mapping.
    Returns a dictionary: key=(Date, StoreCode, StoreName, Account), value=Amount
    """
    aggregation = defaultdict(int)
    
    store_map = mapping_config.get("store_mapping", {})
    account_map = mapping_config.get("account_mapping", {})
    
    for row in deduplicated_rows:
        if len(row) < 25:
            continue
            
        date_str = row[3] # D
        
        # Check Debit Side
        debit_account = row[4] # E
        debit_dept = row[6] # G
        debit_amount_str = row[8] # I
        
        if debit_account in account_map:
            fj_account = account_map[debit_account]
            store_name = debit_dept # Default to dept name
            fj_store_code = store_map.get(store_name, "")
            
            if fj_store_code:
                try:
                    amount = int(debit_amount_str) if debit_amount_str else 0
                    aggregation[(date_str, fj_store_code, store_name, fj_account)] += amount
                except ValueError:
                    pass

        # Check Credit Side (e.g. for Sales)
        credit_account = row[10] # K
        credit_dept = row[12] # M
        credit_amount_str = row[14] # O
        
        if credit_account in account_map:
            fj_account = account_map[credit_account]
            store_name = credit_dept
            fj_store_code = store_map.get(store_name, "")
            
            if fj_store_code:
                try:
                    amount = int(credit_amount_str) if credit_amount_str else 0
                    aggregation[(date_str, fj_store_code, store_name, fj_account)] += amount
                except ValueError:
                    pass
                    
    return aggregation

def generate_report_csv(filepath, aggregation):
    """
    Writes the intermediate aggregation report to a CSV file.
    Format: Date, StoreName, Account, Amount
    """
    try:
        with open(filepath, "w", encoding="cp932", newline='') as f:
            writer = csv.writer(f, lineterminator='\r\n')
            writer.writerow(["日付", "店舗名", "勘定科目", "金額"])
            
            sorted_keys = sorted(aggregation.keys())
            for key in sorted_keys:
                date_str, _, store_name, account = key
                amount = aggregation[key]
                writer.writerow([date_str, store_name, account, amount])
    except Exception as e:
        raise RuntimeError(f"Failed to write report {filepath}: {e}")

def generate_fj_rows(aggregation):
    """
    Converts aggregation data to FJ CSV rows using fixed Row No logic.
    """
    output_rows = []
    sorted_keys = sorted(aggregation.keys())
    
    for key in sorted_keys:
        date_str, store_code, store_name, account = key
        amount = aggregation[key]
        
        # Parse date
        try:
            if date_str.startswith("R."):
                parts = date_str.split("/")
                if len(parts) == 3:
                    era_year = int(parts[0].replace("R.", ""))
                    year = 2018 + era_year
                    month = int(parts[1])
                    day_val = int(parts[2])
                    dt = datetime(year, month, day_val)
                else:
                    raise ValueError("Invalid Reiwa date format")
            else:
                dt = datetime.strptime(date_str, "%Y/%m/%d")
            
            year_month = dt.strftime("%Y%m")
            day = str(dt.day)
        except ValueError:
            year_month = date_str.replace("/", "")[:6]
            day = "1"

        # Determine Row No based on Account
        row_no = ROW_NO_MAPPING.get(account, "38") # Default to 38 (雑費) if not found

        # FJ CSV Columns:
        # "店舗CD","店舗名","年月","日","行Ｎｏ","勘定科目","詳細行Ｎｏ","詳細項目","実績額"
        out_row = [
            store_code,
            store_name,
            year_month,
            day,
            row_no,
            account,
            "1", # Detail Row No
            "",  # Detail Item
            str(amount)
        ]
        output_rows.append(out_row)
        
    return output_rows

def write_fj_csv(filepath, rows):
    """Writes the processed data to a CSV file in FJ format."""
    try:
        with open(filepath, "w", encoding="cp932", newline='') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\r\n')
            writer.writerow(FJ_HEADER)
            writer.writerows(rows)
    except Exception as e:
        raise RuntimeError(f"Failed to write {filepath}: {e}")
