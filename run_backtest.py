# Run: python -m BusinessLogic.vwap_piercing_option_buy.run_backtest --key <path> [--days 30 | --start-date YYYY-MM-DD --end-date YYYY-MM-DD] [--interval 5]
# -*- coding: utf-8 -*-
"""
run_backtest.py

Replays a range of trading days of NIFTY option candles through the VWAP
Piercing pattern (Piercing -> Reclaim -> Confirm -> SL/Exit-1..4, piercing-
window gated, multiple trades/day if SL triggers) and writes one row per
detected trade to the BackTestData tab of the VWAPPiercingOptions Google
Sheet. Rows use the same paper_trade_row shape as the live engine's
PaperTradeData (BackTestData now mirrors that layout) -- option_name/price
fields are just left blank/0.0 since there's no real historical option
premium data. The actual replay logic lives in Logic/backtest_engine.py,
shared with test_pattern_dry_run.py so the two tools can't drift apart.

Date range: either --days N (last N calendar days up to yesterday, default
30) or an explicit --start-date/--end-date pair (both required together,
inclusive). Only actual NSE trading days in that range are replayed.

Two extra columns are appended at the end, BackTestData-only (not part of
PaperTradeData's layout): Interval (the candle interval this run used) and
Best Case Exit -- profit/loss in points for every Exit-1..4 that was hit
before the trade closed (e.g. "Exit1:+23.90, Exit3:+65.20 (Best: Exit3)"),
or "SL" if none of them were ever hit -- see Logic/backtest_engine.py's
describe_exit_outcomes().

The option traded each day is picked from the options' own historical
premiums (cheapest in the target band) -- no futures data is used. Days whose
weekly option contracts have since expired/been delisted from the broker's
instrument master (fetchOHLC returns no data) are skipped with a clear
message rather than failing the whole run.
"""
import argparse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas_market_calendars as mcal

from BusinessLogic.vwap_piercing_option_buy.UserInterface.yaml.login.login import UserInterfaceLogin
from BusinessLogic.vwap_piercing_option_buy.UserInterface.adapter.config.config import UserInterfaceAdapterConfig
from BusinessLogic.vwap_piercing_option_buy.UserInterface.gsheet.backtest.backtest import UserInterfaceBackTest
from BusinessLogic.vwap_piercing_option_buy.Logic.backtest_engine import run_backtest_for_day, describe_exit_outcomes, STATUS_NO_DATA
from BrokerUtility.broker_platform.zebu.zebumynt_utility import zebumynt_utitlity
from BrokerUtility.pal.utility_manager import *

IST = ZoneInfo("Asia/Kolkata")

def get_trading_days_lookback(lookback_days):
    end_date = datetime.now(IST).date() - timedelta(days=1)
    start_date = end_date - timedelta(days=lookback_days)
    return get_trading_days_between(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))


def get_trading_days_between(start_date_str, end_date_str):
    schedule = mcal.get_calendar('NSE').schedule(start_date=start_date_str, end_date=end_date_str)
    return [ts.strftime("%Y-%m-%d") for ts in schedule.index]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backtest the VWAP Piercing pattern over a range of trading days")
    parser.add_argument("--login-yaml", type=str, required=True, help="Path to the broker login YAML file")
    parser.add_argument("--key", type=str, required=True, help="Path to the service account JSON file for output")
    parser.add_argument("--days", type=int, default=None,
                        help="Calendar-day lookback from yesterday (default: 30 if --start-date/--end-date not given)")
    parser.add_argument("--start-date", type=str, default=None, help="Range start, YYYY-MM-DD (inclusive)")
    parser.add_argument("--end-date", type=str, default=None, help="Range end, YYYY-MM-DD (inclusive)")
    parser.add_argument("--interval", type=int, default=None,
                        help="Candle interval in minutes (default: read from Config.candle_interval)")
    parser.add_argument("--index", type=str, default="NIFTY", help="Index name (default: NIFTY)")
    parser.add_argument("--manual-kite-login", action="store_true",
                        help="Use a pasted Kite redirect URL instead of automated browser login")
    args = parser.parse_args()

    if bool(args.start_date) != bool(args.end_date):
        parser.error("--start-date and --end-date must be given together")
    if args.days is not None and args.start_date is not None:
        parser.error("use either --days or --start-date/--end-date, not both")

    login = UserInterfaceLogin(args.login_yaml).get_data()
    obj_utility_manager: utility_manager = utility_manager(manual_kite_login=args.manual_kite_login)
    broker = obj_utility_manager.get_utility_object(login).get_broker_utility()
    
    candle_interval = args.interval
    if candle_interval is None:
        candle_interval = int(UserInterfaceAdapterConfig(args).get_data().candle_interval)
    print("Using candle interval:", candle_interval, "minutes")

    if args.start_date:
        trading_days = get_trading_days_between(args.start_date, args.end_date)
    else:
        trading_days = get_trading_days_lookback(args.days if args.days is not None else 30)

    if not trading_days:
        print("No trading days found in the given range.")
        raise SystemExit(1)
    print(f"Backtesting {len(trading_days)} trading days: {trading_days[0]} -> {trading_days[-1]}\n")

    writer = UserInterfaceBackTest(args.key)

    written, no_entry_days, no_data_days = 0, [], []

    for trade_date in trading_days:
        try:
            results, option_symbols, status = run_backtest_for_day(broker, args.index, trade_date, candle_interval)
        except Exception as e:
            print(f"{trade_date}: exception during backtest -- {e}")
            no_data_days.append(trade_date)
            continue

        if status == STATUS_NO_DATA:
            print(f"{trade_date}: no option data in the {args.index} premium band -- contract likely expired/delisted, skipping")
            no_data_days.append(trade_date)
        elif not results:
            print(f"{trade_date} ({option_symbols}): no valid entry")
            no_entry_days.append(trade_date)
        else:
            for result in results:
                exit_outcomes = describe_exit_outcomes(result)
                writer.write_trade(result, candle_interval, exit_outcomes)
                written += 1
                sl_note = "SL hit" if result.sl_hit.is_hit else "still open at EOD"
                print(f"{trade_date} ({result.option_name}): {result.trade_type} @ {result.entry_trigger_price} "
                     f"({sl_note}, exits: {exit_outcomes}) -- written to BackTestData")

    print(f"\nDone. {written} trade(s) written to BackTestData, "
         f"{len(no_entry_days)} day(s) with no entry, {len(no_data_days)} day(s) skipped (no data).")
    if no_data_days:
        print("Skipped (no data):", ", ".join(no_data_days))
