"""Constants for the MOON by Simaudio integration."""

from datetime import timedelta

DOMAIN = "simaudio_moon"
MANUFACTURER = "Simaudio"

# The device's interface is fragile, so read it gently: once a minute.
UPDATE_INTERVAL = timedelta(seconds=60)

CARD_URL = "/simaudio_moon/simaudio-moon-card.js"
