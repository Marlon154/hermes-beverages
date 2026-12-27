"""Static checks. The page has no build step, so nothing else would notice a missing text."""

import re

from support import ROOT, store_module

PLUGIN = (ROOT / "desktop" / "plugin.js").read_text()


def texts(language: str) -> set[str]:
    block = re.search(rf"^const {language} = \{{\n(.*?)^\}}", PLUGIN, re.DOTALL | re.MULTILINE)[1]
    return set(re.findall(r"^  (\w+):", block, re.MULTILINE))


def test_both_languages_have_every_text_that_is_used():
    assert texts("en") == texts("de")
    used = set(re.findall(r"\bt\('(\w+)'", PLUGIN))
    assert used - texts("en") == set()
    built = ("type_", "stock_", "field_", "error_")  # as in t(`type_${id}`)
    code = PLUGIN[PLUGIN.index("// --- Helpers"):]
    unused = {text for text in texts("en") if not text.startswith(built) and f"'{text}'" not in code}
    assert unused == set()


def test_everything_the_store_knows_has_a_text():
    types, stocks = store_module.TYPES, store_module.STOCKS
    for prefix, values in (("type", types), ("stock", stocks), ("field", store_module.FIELDS)):
        assert {f"{prefix}_{value}" for value in values} <= texts("en")
    for name, values in (("TYPES", types), ("STOCKS", stocks)):
        assert tuple(re.findall(r"'(\w+)'", re.search(rf"^const {name} = \[(.*?)\]", PLUGIN, re.M)[1])) == values


def test_every_error_code_is_translated():
    from_the_api = set(store_module.ERRORS) - {"no_match"} | {"bad_request", "failed"}  # no_match: only for the agent
    assert {text.removeprefix("error_") for text in texts("en") if text.startswith("error_")} == {
        *from_the_api, "connection"}


def test_only_the_modules_hermes_offers_are_imported():
    assert set(re.findall(r"from '([^']+)'", PLUGIN)) <= {"@hermes/plugin-sdk", "react", "react/jsx-runtime"}
