# -*- coding: utf-8 -*-
"""
config.py
"""
from pathlib import Path

from DataTypes.config import load_config_data


class UserInterfaceAdapterConfig:

    def __init__(self, _args):
        config_path = Path(__file__).resolve().parents[3] / "Config" / "strategy_config.json"
        self.data = load_config_data(config_path)

    def get_data(self):
        return self.data
