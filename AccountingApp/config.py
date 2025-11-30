import json
import os

import sys

def get_base_path():
    if getattr(sys, 'frozen', False):
        # Running as compiled exe
        return os.path.dirname(sys.executable)
    else:
        # Running as script
        return os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(get_base_path(), "settings.json")

DEFAULT_MAPPING = {
    "store_mapping": {
        "練馬店": "1001001",
        "池袋店": "1001009",
        "北千住店": "1001013",
        "亀戸店": "1001014",
        "上野店": "1001015",
        "松戸": "1001016",
        "墨田工場": "1001902",
        "天神店": "1002002",
        "岡山cafe": "1002003",
        "岡山一番街店": "1002004",
        "イオンモール倉敷店": "1002005",
        "岡山表町店": "1002006",
        "イオン岡山店": "1002007",
        "杜の街店": "1002008",
        "さんすて倉敷店": "1002010",
        "天神店_2": "1002901",
        "ミナモア広島店": "1003011",
        "広島県庁前本店": "1003012"
    },
    "account_mapping": {
        "売上高": "その他売上高",
        "給料手当": "その他給与",
        "旅費交通費": "通勤交通費",
        "法定福利費": "法定福利費",
        "福利厚生費": "福利厚生費",
        "水道光熱費": "水道光熱費",
        "地代家賃": "地代家賃",
        "リース料": "リース料",
        "減価償却費": "減価償却費",
        "広告宣伝費": "広告宣伝費",
        "通信費": "通信費",
        "消耗品費": "消耗品",
        "租税公課": "租税公課",
        "損害保険料": "保険料",
        "支払手数料": "支払手数料",
        "雑費": "雑費"
    }
}

ROW_NO_MAPPING = {
    "その他売上高": "2",
    "その他給与": "19",
    "通勤交通費": "25",
    "法定福利費": "26",
    "福利厚生費": "27",
    "水道光熱費": "28",
    "通信費": "29",
    "消耗品": "30",
    "広告宣伝費": "31",
    "租税公課": "32",
    "保険料": "33",
    "支払手数料": "34",
    "地代家賃": "35",
    "リース料": "36",
    "減価償却費": "37",
    "雑費": "38"
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return DEFAULT_MAPPING
    return DEFAULT_MAPPING

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
