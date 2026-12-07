<p align="center">
  <a href="https://j000k3r.github.io/probeglass-website/">
    <img src="docs/images/banner.svg" alt="ProbeGlass for Home Assistant: every sensor of your homelab monitor as an entity." width="100%">
  </a>
</p>

<p align="center">
  <a href="https://github.com/J000K3R/probeglass-homeassistant/actions/workflows/validate.yml"><img src="https://github.com/J000K3R/probeglass-homeassistant/actions/workflows/validate.yml/badge.svg" alt="Validate" height="20"></a>
  <a href="https://github.com/J000K3R/probeglass-homeassistant/releases"><img src="https://img.shields.io/github/v/release/J000K3R/probeglass-homeassistant?sort=semver" alt="Release" height="20"></a>
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg" alt="Home Assistant Marketplace" height="20"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT" height="20"></a>
  <a href="https://j000k3r.github.io/probeglass-docs/about"><img src="https://img.shields.io/badge/hobby%20project-no%20support%2C%20no%20warranty-orange" alt="Hobby project" height="20"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=J000K3R&repository=probeglass-homeassistant&category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open this repository in the Home Assistant Marketplace" height="40"></a>
  &nbsp;
  <a href="https://mos-official.net/de/apps.html?search=probeglass"><img src="docs/images/mos-hub.svg" alt="Find ProbeGlass in the MOS Hub" height="40"></a>
</p>

**ProbeGlass for Home Assistant** brings the sensors of your
[ProbeGlass](https://github.com/J000K3R/probeglass) installation into Home
Assistant: whether each one is reachable, its status, its latency and its
uptime. Build automations on them, put them on a dashboard, or have Home
Assistant tell you when the NAS goes quiet.

The integration only reads. It signs in with a read-only key, so nothing in
Home Assistant can change a sensor, a channel or a setting in ProbeGlass.

## What you get

One device for the installation, and one device per ProbeGlass sensor.

| Entity | On each sensor's device |
| --- | --- |
| **Reachable** | On while the sensor answers (up or warning), off while it is down, unknown while paused. |
| **Status** | Up, Warning, Down, Paused or Unknown, with the last message, group, site and why a down sensor is excused (maintenance, or its parent is down). |
| **Latency** | The last probe's response time in ms. |
| **Uptime 24h** | Percent. Uptime 7d and 30d are there too, off by default. |
| **Status since** | When the current status began. |

| Entity | On the ProbeGlass device |
| --- | --- |
| **Problem** | On while at least one sensor is down; lists them in `down_sensors`. |
| **Sensors**, **up**, **with warning**, **down**, **paused** | The counts from the dashboard header. |
| **Uptime 24h**, **Average latency** | The installation as a whole. |

New sensors appear in Home Assistant by themselves. A sensor you delete in
ProbeGlass becomes unavailable; remove its device in Home Assistant when you no
longer want it.

## Requirements

- ProbeGlass **0.5.0** or later (read-only keys arrived there)
- Home Assistant **2026.11** or later for the built-in Marketplace, or
  **2026.3** or later with [HACS](https://hacs.xyz)

## Installation

<!-- ha-marketplace:exclude-start -->
1. Open the Marketplace with the button above. Home Assistant offers to add the
   repository and then to install **ProbeGlass**. On an older Home Assistant
   with HACS, add `https://github.com/J000K3R/probeglass-homeassistant` under
   **HACS → ⋮ → Custom repositories** with the type **Integration** instead.
<!-- ha-marketplace:exclude-end -->
2. Install **ProbeGlass** and restart Home Assistant if it asks you to.
3. In ProbeGlass, open **Settings → Access → Read-only keys** and create a key
   named after Home Assistant. Copy it; it is shown once and starts with `pgr_`.
4. In Home Assistant, go to **Settings → Devices & services → Add integration**,
   pick **ProbeGlass**, and enter the address (for example
   `http://192.168.1.10:8080`) and the key.

If you revoke the key later, Home Assistant asks for a new one. To change the
address, use **Reconfigure** on the integration.

## Example automation

```yaml
automation:
  - alias: "Tell me when something in the homelab breaks"
    triggers:
      - trigger: state
        entity_id: binary_sensor.probeglass_problem
        to: "on"
        for: "00:02:00"
    actions:
      - action: notify.notify
        data:
          title: "ProbeGlass"
          message: >
            Down: {{ state_attr('binary_sensor.probeglass_problem', 'down_sensors') | join(', ') }}
```

## How it works

Every 30 seconds the integration asks ProbeGlass for `/api/summary`, the same
call the dashboard makes, and updates every entity from that one answer. The key
travels in the `X-API-Key` header. Diagnostics downloads leave the key and the
sensor targets out.

## Development

```bash
python3.13 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt ruff
ruff check . && ruff format --check . && pytest -q
```

Pushes run the HACS check (which the Marketplace uses too), hassfest, ruff and the tests.

## Related

- [ProbeGlass](https://github.com/J000K3R/probeglass): the monitor itself
- [Documentation](https://j000k3r.github.io/probeglass-docs/): installation, sensors, channels, the HTTP API
- [Website](https://j000k3r.github.io/probeglass-website/): what it does, with pictures

## License

MIT. ProbeGlass is a hobby project: no support, no warranty.
