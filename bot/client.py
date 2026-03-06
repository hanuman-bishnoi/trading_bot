import hashlib
import hmac
import os
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv
from bot.logging_config import get_logger


class BinanceAPIError(Exception):
    def __init__(self, status_code: int, error_code: int, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        super().__init__(f"Binance API Error [{error_code}]: {message}")


class NetworkError(Exception):
    pass


class BinanceClient:
    BASE_URL = "https://testnet.binancefuture.com"

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        load_dotenv()
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise ValueError("API credentials not found. Set BINANCE_API_KEY and BINANCE_API_SECRET")

        self.logger = get_logger()
        self._client = httpx.Client(
            base_url=self.BASE_URL, timeout=30.0,
            headers={"X-MBX-APIKEY": self.api_key, "Content-Type": "application/x-www-form-urlencoded"}
        )
        self.logger.debug(f"Binance client initialized. Base URL: {self.BASE_URL}")

    def _sign_request(self, params: Dict[str, Any]) -> str:
        query_string = urlencode(params)
        return hmac.new(self.api_secret.encode(), query_string.encode(), hashlib.sha256).hexdigest()

    def _make_request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]] = None,
                      signed: bool = True) -> Dict[str, Any]:
        params = params or {}
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign_request(params)

        url = f"/fapi/v1{endpoint}"
        self.logger.debug(f"API Request: {method} {url}")
        self.logger.debug(f"Parameters: {params}")

        try:
            if method == "GET":
                response = self._client.get(url, params=params)
            elif method == "POST":
                response = self._client.post(url, data=params)
            elif method == "DELETE":
                response = self._client.delete(url, params=params)
            else:
                raise ValueError(f"Unsupported method: {method}")

            self.logger.debug(f"Response Status: {response.status_code}")
            data = response.json() if response.text else {}
            self.logger.debug(f"Response Body: {data}")

            if response.status_code >= 400:
                error_code = data.get("code", -1)
                error_msg = data.get("msg", str(data))
                self.logger.error(f"API Error: Status={response.status_code}, Code={error_code}, Message={error_msg}")
                raise BinanceAPIError(response.status_code, error_code, error_msg)
            return data

        except httpx.TimeoutException as e:
            self.logger.error(f"Timeout: {e}")
            raise NetworkError(f"Request timeout: {e}")
        except httpx.ConnectError as e:
            self.logger.error(f"Connection error: {e}")
            raise NetworkError(f"Connection failed: {e}")

    def get_account_info(self) -> Dict[str, Any]:
        self.logger.info("Fetching account information...")
        return self._make_request("GET", "/balance")

    def get_ticker_price(self, symbol: str) -> Dict[str, Any]:
        self.logger.info(f"Fetching ticker price for {symbol}...")
        return self._make_request("GET", "/ticker/price", {"symbol": symbol}, signed=False)

    def place_order(self, symbol: str, side: str, order_type: str, quantity: str,
                    price: Optional[str] = None, stop_price: Optional[str] = None,
                    time_in_force: str = "GTC") -> Dict[str, Any]:
        params = {"symbol": symbol, "side": side, "type": order_type, "quantity": quantity}
        if order_type in ("LIMIT", "STOP"):
            params["timeInForce"] = time_in_force
        if price:
            params["price"] = price
        if stop_price:
            params["stopPrice"] = stop_price

        self.logger.info(f"Placing {order_type} {side} order: {quantity} {symbol}{f' @ {price}' if price else ''}")
        return self._make_request("POST", "/order", params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        self.logger.info(f"Fetching open orders...")
        params = {"symbol": symbol} if symbol else {}
        return self._make_request("GET", "/openOrders", params)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        self.logger.info(f"Cancelling order {order_id}...")
        return self._make_request("DELETE", "/order", {"symbol": symbol, "orderId": order_id})

    def close(self):
        self._client.close()
        self.logger.debug("HTTP client closed")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
