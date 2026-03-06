#!/usr/bin/env python3
"""Binance Futures Testnet Trading Bot CLI"""

from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import OrderValidator, ValidationError

app = typer.Typer(name="trading-bot", help="Binance Futures Testnet Trading Bot", add_completion=False)
console = Console()


def print_banner():
    console.print("""
[bold blue]╔═══════════════════════════════════════════════════════════════╗
║     BINANCE FUTURES TESTNET TRADING BOT                       ║
║     Place MARKET, LIMIT, and STOP orders on Testnet           ║
╚═══════════════════════════════════════════════════════════════╝[/bold blue]
    """)


def print_order_request(symbol, side, order_type, quantity, price=None, stop_price=None):
    table = Table(title="Order Request Summary", show_header=True)
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Symbol", symbol)
    table.add_row("Side", side)
    table.add_row("Type", order_type)
    table.add_row("Quantity", quantity)
    if price:
        table.add_row("Price", price)
    if stop_price:
        table.add_row("Stop Price", stop_price)
    console.print()
    console.print(table)


def print_order_result(result):
    if result.success:
        table = Table(title="Order Response", show_header=True, title_style="bold green")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("Order ID", str(result.order_id))
        table.add_row("Status", result.status)
        table.add_row("Symbol", result.symbol)
        table.add_row("Side", result.side)
        table.add_row("Type", result.order_type)
        table.add_row("Quantity", result.quantity)
        table.add_row("Executed Qty", result.executed_qty)
        if result.price and result.price != "0":
            table.add_row("Price", result.price)
        if result.avg_price and result.avg_price != "0":
            table.add_row("Avg Price", result.avg_price)
        if result.stop_price and result.stop_price != "0":
            table.add_row("Stop Price", result.stop_price)
        console.print()
        console.print(table)
        console.print()
        console.print(Panel("[bold green]Order placed successfully![/bold green]"))
    else:
        console.print()
        console.print(Panel(f"[bold red]Order Failed[/bold red]\n\n{result.error_message}", border_style="red"))


@app.command("order")
def place_order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g., BTCUSDT)"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "-t", help="MARKET, LIMIT, or STOP"),
    quantity: str = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: Optional[str] = typer.Option(None, "--price", "-p", help="Limit price"),
    stop_price: Optional[str] = typer.Option(None, "--stop-price", help="Stop trigger price"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging")
):
    """Place an order on Binance Futures Testnet."""
    logger = setup_logging("DEBUG" if verbose else "INFO")
    print_banner()

    try:
        logger.info("Validating order parameters...")
        validator = OrderValidator()
        validated = validator.validate_order(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as e:
        console.print(f"\n[bold red]Validation Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    print_order_request(validated.symbol, validated.side.value, validated.order_type.value,
                        str(validated.quantity), str(validated.price) if validated.price else None,
                        str(validated.stop_price) if validated.stop_price else None)

    logger.info("Connecting to Binance Futures Testnet...")
    try:
        with BinanceClient() as client:
            result = OrderManager(client).place_order(validated)
            print_order_result(result)
            if not result.success:
                raise typer.Exit(code=1)
    except ValueError as e:
        console.print(f"\n[bold red]Config Error:[/bold red] {e}")
        raise typer.Exit(code=1)


@app.command("price")
def get_price(symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair")):
    """Get current price for a trading pair."""
    setup_logging("INFO")
    try:
        with BinanceClient() as client:
            ticker = client.get_ticker_price(symbol.upper())
            console.print()
            console.print(Panel(f"[bold cyan]{ticker['symbol']}[/bold cyan]\n\nPrice: [bold green]{ticker['price']}[/bold green] USDT", title="Current Price"))
    except BinanceAPIError as e:
        console.print(f"\n[bold red]API Error:[/bold red] {e.message}")
        raise typer.Exit(code=1)


@app.command("account")
def get_account():
    """Get account balances."""
    setup_logging("INFO")
    try:
        with BinanceClient() as client:
            balances = client.get_account_info()
            table = Table(title="Account Balances", show_header=True)
            table.add_column("Asset", style="cyan")
            table.add_column("Balance", style="green")
            table.add_column("Available", style="yellow")
            for asset in (balances if isinstance(balances, list) else []):
                bal = float(asset.get("balance", 0))
                avail = float(asset.get("availableBalance", asset.get("withdrawAvailable", 0)))
                if bal > 0 or avail > 0:
                    table.add_row(asset.get("asset", "?"), f"{bal:.4f}", f"{avail:.4f}")
            console.print()
            console.print(table)
    except BinanceAPIError as e:
        console.print(f"\n[bold red]API Error:[/bold red] {e.message}")
        raise typer.Exit(code=1)


@app.command("orders")
def list_orders(symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="Filter by symbol")):
    """List open orders."""
    setup_logging("INFO")
    try:
        with BinanceClient() as client:
            orders = client.get_open_orders(symbol.upper() if symbol else None)
            if not orders:
                console.print("\n[yellow]No open orders.[/yellow]")
                return
            table = Table(title="Open Orders", show_header=True)
            table.add_column("Order ID", style="cyan")
            table.add_column("Symbol")
            table.add_column("Side")
            table.add_column("Type")
            table.add_column("Qty")
            table.add_column("Price")
            for o in orders:
                color = "green" if o["side"] == "BUY" else "red"
                table.add_row(str(o["orderId"]), o["symbol"], f"[{color}]{o['side']}[/{color}]",
                              o["type"], o["origQty"], o.get("price", "-"))
            console.print()
            console.print(table)
    except BinanceAPIError as e:
        console.print(f"\n[bold red]API Error:[/bold red] {e.message}")
        raise typer.Exit(code=1)


@app.command("cancel")
def cancel_order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair"),
    order_id: int = typer.Option(..., "--order-id", "-o", help="Order ID to cancel")
):
    """Cancel an open order."""
    setup_logging("INFO")
    try:
        with BinanceClient() as client:
            result = client.cancel_order(symbol.upper(), order_id)
            console.print()
            console.print(Panel(f"[bold green]Order {order_id} cancelled![/bold green]\n\nSymbol: {result['symbol']}\nStatus: {result['status']}", title="Cancelled"))
    except BinanceAPIError as e:
        console.print(f"\n[bold red]API Error:[/bold red] {e.message}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
