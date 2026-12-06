"""Test the Radiator Sync climate."""

from homeassistant.components.climate.const import HVACMode


async def test_climate(hass, setup_integration):
    """Test climate setup and state."""
    state = hass.states.get("climate.living_room_radiator")
    assert state is not None
    assert state.state == HVACMode.HEAT
    assert state.attributes.get("current_temperature") == 20.0
    assert state.attributes.get("temperature") == 21.0

    # Change target temperature via service
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living_room_radiator",
            "temperature": 22.0,
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get("climate.living_room_radiator")
    assert state.attributes.get("temperature") == 22.0


async def test_target_temperature_survives_reload(hass, mock_config_entry):
    """Reloading the entry (e.g. after options change) keeps the user's target."""
    from homeassistant.setup import async_setup_component
    from custom_components.radiator_sync.const import (
        CONF_ROOMS,
        CONF_ROOM_CLIMATE,
    )

    await async_setup_component(hass, "switch", {})
    rooms = dict(mock_config_entry.options[CONF_ROOMS])
    rooms["Living Room"] = {
        **rooms["Living Room"],
        CONF_ROOM_CLIMATE: "climate.living_room_trv",
    }
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={CONF_ROOMS: rooms}
    )

    hass.states.async_set("switch.test_heater", "off")
    hass.states.async_set("sensor.living_room_temp", "20.0")
    hass.states.async_set(
        "climate.living_room_trv",
        "heat",
        {"temperature": 21.0, "min_temp": 5.0, "max_temp": 30.0},
    )

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living_room_radiator", "temperature": 22.5},
        blocking=True,
    )
    await hass.async_block_till_done()

    # The integration drives the physical TRV to its max when heating.
    hass.states.async_set(
        "climate.living_room_trv",
        "heat",
        {"temperature": 30.0, "min_temp": 5.0, "max_temp": 30.0},
    )
    await hass.async_block_till_done()

    assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("climate.living_room_radiator")
    assert state.attributes.get("temperature") == 22.5
