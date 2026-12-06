import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

from BusinessLogic.vwap_piercing_option_buy.UserInterface.adapter.config.config import (
    UserInterfaceAdapterConfig,
)
from DataTypes.config import load_config_data


class TestLocalStrategyConfig(TestCase):
    def test_adapter_loads_strategy_settings_without_google_sheets(self):
        config = UserInterfaceAdapterConfig(
            SimpleNamespace(userinterface=False, key=None)
        ).get_data()

        self.assertEqual(config.candle_interval, 5)
        self.assertEqual(config.start_time, "09:16:15")
        self.assertEqual(config.end_time, "15:30:00")

    def test_loader_rejects_non_positive_candle_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "strategy_config.json"
            config_path.write_text(json.dumps({
                "candle_interval": 0,
                "start_time": "09:16:15",
                "end_time": "15:30:00",
            }), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "candle_interval"):
                load_config_data(config_path)
