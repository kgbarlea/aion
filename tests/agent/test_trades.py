import json
from datetime import datetime

import pytest

from aion.agent.memory import MemoryStore


@pytest.mark.asyncio
async def test_record_and_search_trade(tmp_path):
    # MemoryStore expects a workspace Path; it will create a `memory/` directory inside.
    store = MemoryStore(tmp_path)

    trade = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "instrument": "EURUSD",
        "timeframe": "5m",
        "entry_price": 1.1234,
        "exit_price": 1.1250,
        "pnl": 16.6,
        "size": 100000,
        "direction": "long",
        "notes": "Test trade",
        "tags": ["test", "euro"],
    }

    tid = store.record_trade(trade)
    assert isinstance(tid, int) and tid > 0

    results = store.search_trades(instrument="EURUSD", max_results=10)
    assert len(results) >= 1
    r = results[0]
    assert r["instrument"] == "EURUSD"
    assert abs(r["entry_price"] - 1.1234) < 1e-6


def test_trade_stats(tmp_path):
    store = MemoryStore(tmp_path)

    for i in range(3):
        store.record_trade(
            {
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "instrument": "BTCUSD",
                "entry_price": 100 + i,
                "exit_price": 101 + i,
                "pnl": 1.0 + i,
                "size": 1,
            }
        )

    stats = store.trade_stats(instrument="BTCUSD")
    assert stats["count"] >= 3
    assert stats["sum_pnl"] > 0


def test_cmd_trade_record_and_history(tmp_path, monkeypatch):
    # lightweight test using MemoryStore directly to simulate command behavior
    store = MemoryStore(tmp_path)

    # simulate CLI JSON input
    raw = json.dumps(
        {"instrument": "XAUUSD", "entry_price": 1900, "exit_price": 1910, "pnl": 10}
    )
    tid = store.record_trade(
        {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "instrument": "XAUUSD",
            "entry_price": 1900,
            "exit_price": 1910,
            "pnl": 10,
        }
    )
    assert tid > 0

    results = store.search_trades(instrument="XAUUSD", max_results=5)
    assert any(r["instrument"] == "XAUUSD" for r in results)
