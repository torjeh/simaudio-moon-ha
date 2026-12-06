# MOON by Simaudio for Home Assistant (unofficial)

A Home Assistant integration for MOON by Simaudio hi-fi components. It reads the temperatures,
supply voltages and status that the device measures about itself, and lets you control power,
volume and mute on devices that have them. A dashboard card is included.

It talks to the device over your local network only. There's no cloud account and nothing to install
on the device.

> **Unofficial.** This is a community-made custom integration. It isn't part of Home Assistant, and
> it isn't made, endorsed or supported by Simaudio or by the Home Assistant project. Please report
> problems here, not to Simaudio or Home Assistant.
>
> It uses an undocumented interface on the device that Simaudio could change in a firmware update.

## Supported devices

The integration works with MOON components that have the built-in diagnostics page described
below. Devices confirmed to work:

| Model | Type | What you get |
|---|---|---|
| MOON 491 | Network player / preamp | Temperatures, voltages, status, power, volume, mute |
| MOON 461 | Power amplifier | Temperatures, voltages, status (no volume: it has none) |

Other models will probably work if they have the same diagnostics page. Each device reports its own
list of sensors, so the integration adapts to whatever your model measures.

**To check your device:** open `http://<device-ip>:50003/adc-monitor.html` in a browser on the
same network. If you see a dashboard with temperatures and voltages, the integration can read it.
If you try a model that isn't in the table, please open an issue and say whether it worked, so the
list can grow (see [Reporting a new model](#reporting-a-new-model)).

## Installation

### With HACS

1. In HACS, open the menu (⋮) and choose **Custom repositories**.
2. Add this repository's URL with the type **Integration**.
3. Find **MOON by Simaudio (unofficial)** in HACS, download it, and restart Home Assistant.

### By hand

Copy the `custom_components/simaudio_moon` folder into the `custom_components` folder of your Home
Assistant configuration (create it if it doesn't exist), then restart Home Assistant.

## Setup

1. Go to **Settings → Devices & services → Add integration** and choose **MOON by Simaudio (unofficial)**.
2. Fill in:
   - **IP address**: the device's address on your network. Your router's list of connected devices
     shows it. Give the device a fixed address (a DHCP reservation in your router) so it doesn't
     change later.
   - **Name** (optional): what to call the device in Home Assistant, for example "Living room
     streamer". Leave it empty to use the model name the device reports, such as "MOON 491".
3. Repeat for each MOON device you want to add.

To rename a device later, open it under **Settings → Devices & services → MOON by Simaudio (unofficial)** and
rename it there. Entity IDs are based on the name, so set the name you want before you build
dashboards and automations, or let Home Assistant update the entity IDs when you rename.

If the device gets a new IP address, you don't need to set it up again: open
**Settings → Devices & services → MOON by Simaudio (unofficial)**, choose **⋮ → Reconfigure** on the device, and
enter the new address. Its entities, history and dashboards stay as they are. Adding the device
again from its new address does the same.

## What you get

All entities belong to one device per MOON component. In the examples below the device is called
"MOON 491".

| Entity | Example | Notes |
|---|---|---|
| Temperature sensors | `sensor.moon_491_main_temperature` | One per temperature the device measures. |
| Voltage sensors | `sensor.moon_491_analog_15v` | The internal supply voltages. Listed under *Diagnostic*. |
| Status sensors | `sensor.moon_491_input` | Whichever of power state, input, audio detect, DC protection and power mode the device reports. |
| Media player | `media_player.moon_491` | Only on devices with volume control. Power, volume up/down and mute. |

Every temperature and voltage sensor has `min` and `max` attributes: the limits the device itself
considers normal. They're useful for alerts. This automation, for example, notifies you when the
amplifier gets within 15 °C of its limit:

```yaml
triggers:
  - trigger: template
    value_template: >
      {{ states('sensor.moon_461_main_temperature') | float(0)
         > state_attr('sensor.moon_461_main_temperature', 'max') - 15 }}
actions:
  - action: notify.notify          # replace with your own notifier
    data:
      message: "The MOON 461 is running hot: {{ states('sensor.moon_461_main_temperature') }} °C"
```

The device is read once a minute. Volume can only be stepped up and down, because the device offers
no way to set an exact level, so there's no volume slider. The device's own volume number is
available as the `moon_volume` attribute of the media player.

Some readings are expected to look wrong in standby. A power amplifier switches its main supplies
off in standby, so those voltages read close to 0 V and fall outside their normal range until the
amplifier is switched on.

## Dashboard card

The integration includes a card, so there's no separate download or resource to add. Edit a
dashboard, choose **Add card**, and search for **MOON by Simaudio**.

The card shows:

- the device's temperatures, each with its limit, in red if out of range
- volume down/up and mute buttons (on devices with volume control)
- any extra entities you choose, such as an amplifier's temperatures on your streamer's card

Clicking a row opens that sensor's history. In the card editor you pick the device, an optional
title, and any extra entities. In YAML:

```yaml
type: custom:simaudio-moon-card
entity: media_player.moon_491       # any entity of the device; use a sensor for an amplifier
title: Living room                  # optional, defaults to the device name
entities:                           # optional extra rows
  - sensor.moon_461_main_temperature
  - sensor.moon_461_left_amp_temperature_1
```

## Troubleshooting

**"Could not reach the device" during setup**
Check that `http://<device-ip>:50003/adc-monitor.html` opens in a browser. If it doesn't, the IP
address is wrong or your network blocks the connection between Home Assistant and the device. If
the page opens but setup still fails, see the next point.

**Sensors become unavailable and stay that way**
The device's interface can stop responding while the device itself keeps working: music plays and
the diagnostics page still loads, but no data comes back. Switching the device off at the mains for
a few seconds fixes it. The integration asks for data at most once a minute, one request at a time,
to keep the load on the device low. Avoid also running other tools that poll the device often.

**A sensor is red on the card**
The reading is outside the range the device itself reports as normal. On a power amplifier in
standby, that's expected for the main supply voltages. A temperature in red deserves a look:
check the ventilation around the unit.

## Reporting a new model

If you try a model that isn't listed, please open an issue with the model name, whether setup
worked, and the device's diagnostics. To get them, open the device under
**Settings → Devices & services → MOON by Simaudio (unofficial)** and choose **⋮ → Download diagnostics**. The
file contains everything the device reports, with its IP address and serial number removed.

## Removing the integration

1. Go to **Settings → Devices & services → MOON by Simaudio (unofficial)**.
2. For each device, open the **⋮** menu and choose **Delete**.
3. If you installed with HACS, remove **MOON by Simaudio (unofficial)** in HACS as well. If you installed by hand,
   delete the `custom_components/simaudio_moon` folder. Then restart Home Assistant.

Remove any dashboard cards that use the integration first, or they'll show an error.

## Development

The integration is a handful of short files in `custom_components/simaudio_moon`:

| File | Purpose |
|---|---|
| `api.py` | Talks to the device |
| `__init__.py` | Setup, and serving the dashboard card |
| `coordinator.py` | Reads the device once a minute |
| `entity.py` | What all the entities share: the device they belong to |
| `config_flow.py` | The setup and reconfigure dialogs |
| `sensor.py` | Temperature, voltage and status sensors |
| `media_player.py` | Power, volume and mute |
| `diagnostics.py` | The *Download diagnostics* file |
| `strings.json`, `icons.json` | Texts and icons (copy `strings.json` to `translations/en.json` after editing) |
| `simaudio-moon-card.js` | The dashboard card |

Run the tests with:

```bash
pip install -r requirements_test.txt
pytest
```

On GitHub, every push runs the tests plus Home Assistant's and HACS's own validation
(`.github/workflows`).

The tests use readings captured from a real MOON 491 and 461, so no device is needed.

## License

MIT. See [LICENSE](LICENSE).

## Trademarks

MOON and Simaudio are trademarks of Simaudio Ltd. They're used here only to say which devices
this integration works with.
