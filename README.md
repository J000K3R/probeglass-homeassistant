<p align="center">
  <a href="https://j000k3r.github.io/probeglass-website/">
    <img src="docs/images/banner.svg" alt="ProbeGlass for Home Assistant: every sensor of your homelab monitor as an entity." width="100%">
  </a>
</p>

<p align="center">
  <a href="https://github.com/J000K3R/probeglass-homeassistant/actions/workflows/validate.yml"><img src="https://github.com/J000K3R/probeglass-homeassistant/actions/workflows/validate.yml/badge.svg" alt="Validate" height="20"></a>
  <a href="https://github.com/J000K3R/probeglass-homeassistant/releases"><img src="https://img.shields.io/github/v/release/J000K3R/probeglass-homeassistant?sort=semver" alt="Release" height="20"></a>
  <a href="https://github.com/hacs/default/pull/15879"><img src="https://img.shields.io/badge/HACS-Default-41BDF5.svg" alt="In the HACS default catalog" height="20"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT" height="20"></a>
  <a href="https://j000k3r.github.io/probeglass-docs/about"><img src="https://img.shields.io/badge/hobby%20project-no%20support%2C%20no%20warranty-orange" alt="Hobby project" height="20"></a>
</p>

<p align="center">
  <a href="https://github.com/J000K3R/probeglass"><b>ProbeGlass</b></a> ·
  <a href="https://j000k3r.github.io/probeglass-website/"><b>Website</b></a> ·
  <a href="https://j000k3r.github.io/probeglass-website/demo.html"><b>Live demo</b></a> ·
  <a href="https://j000k3r.github.io/probeglass-docs/"><b>Documentation</b></a> ·
  <a href="https://mos-official.net/de/apps.html?search=probeglass"><b>MOS Hub</b></a>
</p>

**ProbeGlass for Home Assistant** brings the sensors of your
[ProbeGlass](https://github.com/J000K3R/probeglass) installation into Home
Assistant: whether each one is reachable, its status, its latency and its
uptime. Build automations on them, put them on a dashboard, or have Home
Assistant tell you when the NAS goes quiet.

The integration only reads. It signs in with a read-only key, so nothing in
Home Assistant can change a sensor, a channel or a setting in ProbeGlass.

> ProbeGlass is a vibe-coded hobby project: written in dialogue with an AI coding agent, MIT licensed, no warranty.
> This integration is made the same way. [Who makes this, and how](https://j000k3r.github.io/probeglass-docs/about).

<p align="center">
  <a href="https://j000k3r.github.io/probeglass-website/demo.html"><img src="docs/images/headings/live-demo.svg" alt="Open the live demo: the real ProbeGlass dashboard in your browser" width="49%"></a>
  <a href="https://mos-official.net/de/apps.html?search=probeglass"><img src="docs/images/headings/mos-hub-card.svg" alt="Install ProbeGlass from the MOS Hub: one click on MOS, nothing to prepare by hand" width="49%"></a>
</p>

<a name="what-you-get"></a>
<p><img src="docs/images/headings/get.svg" alt="What you get" width="100%"></p>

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

<a name="requirements"></a>
<p><img src="docs/images/headings/requirements.svg" alt="Requirements" width="100%"></p>

- ProbeGlass **0.5.0** or later (read-only keys arrived there)
- Home Assistant **2026.11** or later for the built-in Marketplace, or
  **2026.3** or later with [HACS](https://hacs.xyz)

<a name="installation"></a>
<p><img src="docs/images/headings/install.svg" alt="Installation" width="100%"></p>

1. In Home Assistant, open **HACS** (the **Marketplace** since 2026.11), search
   for **ProbeGlass** and install it.
2. Restart Home Assistant if it asks you to.

   <!-- ha-marketplace:exclude-start -->
   Not found? Open it directly with this button, or on an older Home Assistant
   add `https://github.com/J000K3R/probeglass-homeassistant` under
   **HACS → ⋮ → Custom repositories** with the type **Integration**.

   <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=J000K3R&repository=probeglass-homeassistant&category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open this repository in the Home Assistant Marketplace" height="40"></a>
   <!-- ha-marketplace:exclude-end -->
3. In ProbeGlass, open **Settings → Access → Read-only keys** and create a key
   named after Home Assistant. Copy it; it is shown once and starts with `pgr_`.
4. In Home Assistant, go to **Settings → Devices & services → Add integration**,
   pick **ProbeGlass**, and enter the address (for example
   `http://192.168.1.10:8080`) and the key.

If you revoke the key later, Home Assistant asks for a new one. To change the
address, use **Reconfigure** on the integration.

<a name="example-automation"></a>
<p><img src="docs/images/headings/automation.svg" alt="Example automation" width="100%"></p>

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

<a name="how-it-works"></a>
<p><img src="docs/images/headings/how.svg" alt="How it works" width="100%"></p>

Every 30 seconds the integration asks ProbeGlass for `/api/summary`, the same
call the dashboard makes, and updates every entity from that one answer. The key
travels in the `X-API-Key` header. Diagnostics downloads leave the key and the
sensor targets out.

<a name="development"></a>
<p><img src="docs/images/headings/development.svg" alt="Development" width="100%"></p>

```bash
python3.13 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt ruff
ruff check . && ruff format --check . && pytest -q
```

Pushes run the HACS check (which the Marketplace uses too), hassfest, ruff and the tests.

<a name="related"></a>
<p><img src="docs/images/headings/related.svg" alt="The ProbeGlass family" width="100%"></p>

| | |
| --- | --- |
| [**ProbeGlass**](https://github.com/J000K3R/probeglass) | The monitor itself: one container, one SQLite file |
| [**Website**](https://j000k3r.github.io/probeglass-website/) | What it does, with pictures |
| [**Live demo**](https://j000k3r.github.io/probeglass-website/demo.html) | The real dashboard in your browser, filled with demo data |
| [**Documentation**](https://j000k3r.github.io/probeglass-docs/) | Installation, sensors, channels, the HTTP API |
| [**MOS Hub**](https://mos-official.net/de/apps.html?search=probeglass) | Install ProbeGlass on MOS with one click |

<a name="license"></a>
<p><img src="docs/images/headings/license.svg" alt="License" width="100%"></p>

MIT, see [LICENSE](LICENSE).
