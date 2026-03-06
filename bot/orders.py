from dataclasses import dataclass
from typing import Any, Dict, Optional
from bot.client import BinanceClient, BinanceAPIError, NetworkError
from bot.logging_config import get_logger
from bot.validators import OrderParams, OrderType


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    quantity: Optional[str] = None
    executed_qty: Optional[str] = None
    price: Optional[str] = None
    avg_price: Optional[str] = None
    stop_price: Optional[str] = None
    error_message: Optional[str] = None


class OrderManager:
    def __init__(self, client: BinanceClient):
        self.client = client
        self.logger = get_logger()

    def place_order(self, params: OrderParams) -> OrderResult:
        self.logger.info("=" * 60)
        self.logger.info("ORDER REQUEST SUMMARY")
        self.logger.info("=" * 60)
        self.logger.info(f"  Symbol:     {params.symbol}")
        self.logger.info(f"  Side:       {params.side.value}")
        self.logger.info(f"  Type:       {params.order_type.value}")
        self.logger.info(f"  Quantity:   {params.quantity}")
        if params.price:
            self.logger.info(f"  Price:      {params.price}")
        if params.stop_price:
            self.logger.info(f"  Stop Price: {params.stop_price}")
        self.logger.info("=" * 60)

        try:
            api_type = "STOP" if params.order_type == OrderType.STOP_LIMIT else params.order_type.value
            response = self.client.place_order(
                symbol=params.symbol,
                side=params.side.value,
                order_type=api_type,
                quantity=str(params.quantity),
                price=str(params.price) if params.price else None,
                stop_price=str(params.stop_price) if params.stop_price else None,
                time_in_force=params.time_in_force
            )
            result = self._parse_response(response)
            self._log_success(result)
            return result

        except BinanceAPIError as e:
            self.logger.error(f"Order failed: {e.message}")
            return OrderResult(success=False, symbol=params.symbol, side=params.side.value,
                               order_type=params.order_type.value, quantity=str(params.quantity),
                               error_message=f"API Error [{e.error_code}]: {e.message}")

        except NetworkError as e:
            self.logger.error(f"Network error: {e}")
            return OrderResult(success=False, symbol=params.symbol, error_message=f"Network Error: {e}")

        except Exception as e:
            self.logger.exception(f"Unexpected error: {e}")
            return OrderResult(success=False, error_message=f"Error: {e}")

    def _parse_response(self, response: Dict[str, Any]) -> OrderResult:
        return OrderResult(
            success=True,
            order_id=response.get("orderId"),
            symbol=response.get("symbol"),
            side=response.get("side"),
            order_type=response.get("type"),
            status=response.get("status"),
            quantity=response.get("origQty"),
            executed_qty=response.get("executedQty"),
            price=response.get("price"),
            avg_price=response.get("avgPrice"),
            stop_price=response.get("stopPrice")
        )

    def _log_success(self, result: OrderResult):
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("ORDER RESPONSE DETAILS")
        self.logger.info("=" * 60)
        self.logger.info(f"  Order ID:      {result.order_id}")
        self.logger.info(f"  Status:        {result.status}")
        self.logger.info(f"  Symbol:        {result.symbol}")
        self.logger.info(f"  Side:          {result.side}")
        self.logger.info(f"  Type:          {result.order_type}")
        self.logger.info(f"  Quantity:      {result.quantity}")
        self.logger.info(f"  Executed Qty:  {result.executed_qty}")
        if result.price and result.price != "0":
            self.logger.info(f"  Price:         {result.price}")
        if result.avg_price and result.avg_price != "0":
            self.logger.info(f"  Avg Price:     {result.avg_price}")
        if result.stop_price and result.stop_price != "0":
            self.logger.info(f"  Stop Price:    {result.stop_price}")
        self.logger.info("=" * 60)
        self.logger.info("SUCCESS: Order placed successfully!")
        self.logger.info("=" * 60)
