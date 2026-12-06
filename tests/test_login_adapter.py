from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from BusinessLogic.vwap_piercing_option_buy.UserInterface.adapter.login.login import (
    UserInterfaceAdapterLogin,
)


class TestLoginAdapters(TestCase):
    def test_preloaded_yaml_login_data_is_used_without_reloading_yaml(self):
        login_data = object()
        args = SimpleNamespace(
            userinterface="gsheet",
            key="credentials.json",
            login_yaml="credentials.yml",
            login_data=login_data,
        )

        with patch(
            f"{UserInterfaceAdapterLogin.__module__}.YamlUserInterfaceLogin"
        ) as yaml_login:
            adapter = UserInterfaceAdapterLogin(args)

        self.assertIs(adapter.get_data(), login_data)
        yaml_login.assert_not_called()

    def test_missing_login_yaml_data_does_not_fall_back_to_gsheet(self):
        args = SimpleNamespace(userinterface="gsheet", key="credentials.json")

        with self.assertRaisesRegex(ValueError, "--login-yaml"):
            UserInterfaceAdapterLogin(args)
