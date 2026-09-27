"""Tests for what the README promises is sent: one module of the package can
reach the network, one caller reaches that module, and both are named here
so that a second one is a decision and not an accident."""

import ast
import os

_PACKAGE = os.path.dirname(os.path.abspath(__file__))

_SENDS = "hook/usage_endpoint.py"
_ASKS = "hook/model_limits.py"
_GUARDED_CALLER = "hook/status_line.py"
_NAMES_THE_URL = "setup/model_week.py"

_NETWORK = ("urllib.request", "urllib3", "http", "socket", "ssl", "ftplib",
            "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc", "requests",
            "httpx", "aiohttp", "asyncio", "socketserver", "webbrowser")
_BARE = "urllib"

_A_SECOND_SENDER = (
    "{} imports what can reach the network. The README says one module can, "
    "{}, and only after the model week was turned on: send from there behind "
    "panel/options.py, or change what the README promises.")
_A_SECOND_CALLER = (
    "{} imports {}. The one caller of it asks panel/options.py first: reach "
    "it through that caller, or ask the option in the new one and name it "
    "here.")


def _shipped():
    """{path under the package: its source parsed} for every module that is
    not a test."""
    parsed = {}
    for folder, _, names in os.walk(_PACKAGE):
        for name in names:
            if name.endswith(".py") and not _is_a_test(name):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as handle:
                    parsed[os.path.relpath(path, _PACKAGE)] = ast.parse(
                        handle.read())
    return parsed


def _is_a_test(name):
    return name.endswith("_test.py") or name == "conftest.py"


def _imports(module):
    """Every dotted name the parsed `module` imports, a `from a import b`
    counted as both `a` and `a.b`."""
    names = set()
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
            names.update("{}.{}".format(node.module, alias.name)
                         for alias in node.names)
    return names


def _reaches_the_network(name):
    return name == _BARE or any(
        name == library or name.startswith(library + ".")
        for library in _NETWORK)


def _importers_of(module_name):
    """The shipped modules importing panel.hook.`module_name`."""
    wanted = "panel.hook.{}".format(module_name)
    return sorted(path for path, module in _shipped().items()
                  if wanted in _imports(module))


def _attributes_read(module, name):
    """Every attribute the parsed `module` reads off the name `name`."""
    return {node.attr for node in ast.walk(module)
            if isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name) and node.value.id == name}


def G_the_package_W_searched_T_there_are_modules_to_hold_to_the_promise():
    assert {_SENDS, _ASKS, _GUARDED_CALLER, _NAMES_THE_URL} <= set(_shipped())


def G_the_package_W_searched_T_one_module_can_reach_the_network():
    senders = sorted(path for path, module in _shipped().items()
                     if any(_reaches_the_network(name)
                            for name in _imports(module)))
    assert senders == [_SENDS], _A_SECOND_SENDER.format(
        [path for path in senders if path != _SENDS], _SENDS)


def G_the_package_W_searched_T_the_status_line_alone_asks_for_the_week():
    callers = _importers_of("model_limits")
    assert callers == [_GUARDED_CALLER], _A_SECOND_CALLER.format(
        [path for path in callers if path != _GUARDED_CALLER], _ASKS)


def G_the_package_W_searched_T_the_endpoint_is_imported_to_ask_or_to_name():
    importers = _importers_of("usage_endpoint")
    assert importers == sorted([_ASKS, _NAMES_THE_URL]), (
        _A_SECOND_CALLER.format(importers, _SENDS))


def G_the_setup_W_parsed_T_all_it_reads_off_the_endpoint_is_its_address():
    module = _shipped()[_NAMES_THE_URL]
    assert _attributes_read(module, "usage_endpoint") == {"URL"}


def G_the_status_line_W_parsed_T_it_reads_the_option_it_asks_first():
    module = _shipped()[_GUARDED_CALLER]
    assert _attributes_read(module, "options") == {"is_on", "MODEL_WEEK"}
    assert _attributes_read(module, "model_limits") == {"payload"}


def G_an_import_of_each_kind_W_imports_T_every_dotted_name_it_brings_in():
    module = ast.parse("import socket\nimport urllib.parse as parse\n"
                       "from urllib import request\nfrom http.client import "
                       "HTTPSConnection\n")
    assert _imports(module) == {
        "socket", "urllib.parse", "urllib", "urllib.request", "http.client",
        "http.client.HTTPSConnection"}


def G_the_names_the_package_does_import_W_judged_T_only_the_senders_reach():
    reaching = ("urllib", "urllib.request", "urllib.request.urlopen", "http",
                "http.client", "socket", "requests", "requests.adapters")
    staying = ("urllib.parse", "urllib.parse.quote", "json", "sqlite3",
               "subprocess", "httplib2x", "sockets", "os.path")
    assert all(_reaches_the_network(name) for name in reaching)
    assert not any(_reaches_the_network(name) for name in staying)
