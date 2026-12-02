"""The portable C4 catalog artifact is a real, reproducible HA publication."""

from custom_components.ha_gesture_bridge.sensor import names_page_key
from tools.generate_catalog_fixtures import catalog_fixture
from tools.validate_gesture_contract import validate_state


async def test_catalog_export_contains_names_and_real_aggregates(hass):
    fixture = await catalog_fixture(hass)
    states = {state["entity_id"]: state for state in fixture["states"]}
    catalog = states[fixture["catalog_entity_id"]]["attributes"]
    rows = {row["entity_id"]: row for index in range(1, catalog["catalog_names_pages"] + 1)
            for row in catalog[names_page_key(index)]}
    # The two gesture controls replace their linked ordinary load entries.
    assert fixture["catalog_rows"] == len(rows) == 62
    assert not {"switch.catalog_switch_00", "light.catalog_light_00"}.intersection(rows)
    assert len(fixture["states"]) > 50
    assert {row["area_name"] for row in rows.values()} == {"Fixture Office"}
    for entity_id in fixture["gesture_entity_ids"]:
        state = states[entity_id]
        validate_state(state)
        assert state["attributes"]["bridge_update_kind"] == "snapshot"
        assert "gesture_sequence" not in state["attributes"]
        choice = rows[entity_id]
        assert choice["domain"] == "event"
        assert choice["entity_aliases"] == [state["attributes"]["bridge_load"]["entity_id"]]
