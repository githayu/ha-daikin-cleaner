"""ダイキン空気清浄機の定数"""

from datetime import timedelta

DOMAIN = "daikin_cleaner"

CONF_CLIENT_ID = "client_id"
CONF_CLIENT_SECRET = "client_secret"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_TERMINAL_ID = "terminalid"
CONF_PORT = "port"
CONF_API_HOST = "api_host"
CONF_TOKEN_URL = "token_url"
CONF_USERINFO_URL = "userinfo_url"

DEFAULT_API_HOST = "https://api.daikinsmartdb.jp"
DEFAULT_TOKEN_URL = "https://prod-dsioti.daikinsmartdb.jp/dsioti/oauth2/token"
DEFAULT_USERINFO_URL = "https://prod-dsioti.daikinsmartdb.jp/dsioti/oauth2/userinfo"
DEFAULT_PORT = "30050"

SCAN_INTERVAL = timedelta(seconds=30)

# 運転モード (mode) の値と表示名
MODES: dict[str, str] = {
    "0": "通常",
    "1": "おまかせ",
    "2": "節電",
    "3": "花粉",
    "4": "のど・はだ",
    "5": "サーキュレーター",
}

# 風量 (airvol) の値と表示名。mode が 0 のときだけ効く
FAN_SPEEDS: dict[str, str] = {
    "0": "自動",
    "1": "しずか",
    "2": "弱",
    "3": "標準",
    "5": "ターボ",
}

# 加湿 (humd) の値と表示名。4 は mode 1・4 のときに機器が自分で決める値
HUMIDITY_LEVELS: dict[str, str] = {
    "0": "切",
    "1": "ひかえめ",
    "2": "標準",
    "3": "高め",
    "4": "おまかせ",
}
