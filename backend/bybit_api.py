import hashlib
import hmac
import time
import urllib.parse
from typing import Dict, List, Optional

import requests


class BybitClient:
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = "https://api-testnet.bybit.com" if testnet else "https://api.bybit.com"

    def _sign(self, params: Dict[str, str], timestamp: str, recv_window: str) -> str:
        query = urllib.parse.urlencode(params)
        raw = f"{timestamp}{self.api_key}{recv_window}{query}"
        return hmac.new(self.api_secret.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()

    def _get(self, path: str, params: Dict[str, str]) -> Dict:
        timestamp = str(int(time.time() * 1000))
        recv_window = "5000"
        sign = self._sign(params, timestamp, recv_window)

        headers = {
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-SIGN": sign,
            "X-BAPI-TIMESTAMP": timestamp,
            "X-BAPI-RECV-WINDOW": recv_window,
        }

        response = requests.get(
            f"{self.base_url}{path}",
            params=params,
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("retCode") != 0:
            raise RuntimeError(f"Bybit error: {data}")
        return data

    def fetch_spot_executions(self, start_ms: Optional[int] = None, end_ms: Optional[int] = None) -> List[Dict]:
        all_items: List[Dict] = []
        cursor = ""

        while True:
            params: Dict[str, str] = {
                "category": "spot",
                "limit": "100",
            }
            if start_ms is not None:
                params["startTime"] = str(start_ms)
            if end_ms is not None:
                params["endTime"] = str(end_ms)
            if cursor:
                params["cursor"] = cursor

            data = self._get("/v5/execution/list", params)
            result = data.get("result", {})
            items = result.get("list", [])
            all_items.extend(items)

            next_cursor = result.get("nextPageCursor", "")
            if not next_cursor:
                break
            cursor = next_cursor

        return all_items
