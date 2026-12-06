# -*- coding: utf-8 -*-
"""
login.py
"""
import sys

from ...yaml.login import UserInterfaceLogin as YamlUserInterfaceLogin
sys.path.append('../interfaces')   # path to directory containing helper.py


class UserInterfaceAdapterLogin:

    def __init__(self, args):
        self.login_data = getattr(args, "login_data", None)
        if self.login_data is None:
            login_yaml = getattr(args, "login_yaml", None)
            if not login_yaml:
                raise ValueError("broker login requires --login-yaml")
            self.login_data = YamlUserInterfaceLogin(login_yaml).get_data()

    def get_data(self):
        return self.login_data
