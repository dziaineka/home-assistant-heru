"""Button platform for HERU."""
import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.util.dt import now as hass_now
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    BUTTON_CLASS_SET_TIME,
    BUTTON_CLASS_START,
    DOMAIN,
    HERU_BUTTONS,
)

from .entity import HeruEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_devices):
    """Setup button platform."""
    _LOGGER.debug("Heru.button.py")
    coordinator = hass.data[DOMAIN]["coordinator"]

    buttons = []
    for button in HERU_BUTTONS:
        if button["entity_class"] == BUTTON_CLASS_START:
            buttons.append(HeruButtonStart(coordinator, button, entry))
        elif button["entity_class"] == BUTTON_CLASS_SET_TIME:
            buttons.append(HeruButtonSetTime(coordinator, button, entry))
    async_add_devices(buttons)


class HeruButton(HeruEntity, ButtonEntity):
    """HERU button class."""

    def __init__(self, coordinator: CoordinatorEntity, idx, entry):
        _LOGGER.debug("HeruButton.__init__()")
        super().__init__(coordinator, idx, entry)
        self.coordinator = coordinator
        self.idx = idx
        self.modbus_address = self.idx["modbus_address"]


class HeruButtonStart(HeruButton):
    """HERU start button class."""

    async def async_press(self) -> None:
        """Press the button."""
        _LOGGER.debug("HeruButtonStart.async_press()")
        result = await self.coordinator.write_coil_by_address(self.modbus_address, True)
        _LOGGER.debug("async_press: %s", result)


class HeruButtonSetTime(HeruButton):
    """HERU set time button class.

    Gen 3 clock (4x00060-4x00063): weekday, hours and minutes go to a buffer,
    the write of seconds copies the buffer to the clock. A read of 4x00060
    reloads the buffer from the clock, so no poll is allowed between the writes.
    """

    async def async_press(self) -> None:
        """Press the button."""
        _LOGGER.debug("HeruButtonSetTime.async_press()")

        async with self.coordinator.lock:
            now = hass_now()
            await self.coordinator.write_register_by_address("4x00060", now.weekday(), refresh=False)
            await self.coordinator.write_register_by_address("4x00061", now.hour, refresh=False)
            await self.coordinator.write_register_by_address("4x00062", now.minute, refresh=False)
            await self.coordinator.write_register_by_address("4x00063", now.second, refresh=False)
        await self.coordinator.async_request_refresh()
