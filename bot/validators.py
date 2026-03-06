from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Optional
from bot.logging_config import get_logger


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LIMIT = "STOP"


@dataclass
class OrderParams:
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    time_in_force: str = "GTC"


class ValidationError(Exception):
    pass


class OrderValidator:
    VALID_SYMBOLS = [
        "BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT",
        "DOGEUSDT", "SOLUSDT", "DOTUSDT", "MATICUSDT", "LTCUSDT"
    ]

    def __init__(self):
        self.logger = get_logger()

    def validate_symbol(self, symbol: str) -> str:
        if not symbol:
            raise ValidationError("Symbol cannot be empty")
        symbol = symbol.upper().strip()
        if symbol not in self.VALID_SYMBOLS:
            self.logger.warning(f"Symbol '{symbol}' not in known list, Binance will validate")
        self.logger.debug(f"Symbol validated: {symbol}")
        return symbol

    def validate_side(self, side: str) -> OrderSide:
        if not side:
            raise ValidationError("Side cannot be empty")
        try:
            order_side = OrderSide(side.upper().strip())
            self.logger.debug(f"Side validated: {order_side.value}")
            return order_side
        except ValueError:
            raise ValidationError(f"Invalid side '{side}'. Must be BUY or SELL")

    def validate_order_type(self, order_type: str) -> OrderType:
        if not order_type:
            raise ValidationError("Order type cannot be empty")
        order_type = order_type.upper().strip()
        if order_type in ("STOP", "STOP_LIMIT", "STOP-LIMIT"):
            order_type = "STOP"
        try:
            ot = OrderType(order_type)
            self.logger.debug(f"Order type validated: {ot.value}")
            return ot
        except ValueError:
            raise ValidationError(f"Invalid order type '{order_type}'. Use MARKET, LIMIT, or STOP")

    def validate_quantity(self, quantity: str) -> Decimal:
        if not quantity:
            raise ValidationError("Quantity cannot be empty")
        try:
            qty = Decimal(str(quantity).strip())
        except InvalidOperation:
            raise ValidationError(f"Invalid quantity: '{quantity}'")
        if qty <= 0:
            raise ValidationError("Quantity must be greater than 0")
        self.logger.debug(f"Quantity validated: {qty}")
        return qty

    def validate_price(self, price: Optional[str], required: bool = False) -> Optional[Decimal]:
        if not price:
            if required:
                raise ValidationError("Price is required for this order type")
            return None
        try:
            p = Decimal(str(price).strip())
        except InvalidOperation:
            raise ValidationError(f"Invalid price: '{price}'")
        if p <= 0:
            raise ValidationError("Price must be greater than 0")
        self.logger.debug(f"Price validated: {p}")
        return p

    def validate_order(self, symbol: str, side: str, order_type: str, quantity: str,
                       price: Optional[str] = None, stop_price: Optional[str] = None) -> OrderParams:
        self.logger.info("Validating order parameters...")
        
        validated_symbol = self.validate_symbol(symbol)
        validated_side = self.validate_side(side)
        validated_type = self.validate_order_type(order_type)
        validated_qty = self.validate_quantity(quantity)
        
        price_required = validated_type in (OrderType.LIMIT, OrderType.STOP_LIMIT)
        validated_price = self.validate_price(price, required=price_required)
        
        validated_stop_price = None
        if validated_type == OrderType.STOP_LIMIT:
            if not stop_price:
                raise ValidationError("Stop price required for STOP orders")
            validated_stop_price = self.validate_price(stop_price, required=True)
        
        self.logger.info("Order parameters validated successfully")
        return OrderParams(
            symbol=validated_symbol, side=validated_side, order_type=validated_type,
            quantity=validated_qty, price=validated_price, stop_price=validated_stop_price
        )
