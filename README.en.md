# HomeSentinel 0.12.1 · Bluetooth

[Deutsche Anleitung](README.de.md)

HomeSentinel records BLE observations from Home Assistant's existing Bluetooth scanners, including proxies. It requires no cloud credentials or ESPHome firmware changes. It is not a reliable means of identifying people.

## Quick installation

1. **Download HomeSentinel.** Click the first button, confirm your Home Assistant address if prompted, then start the download in Marketplace or HACS.
2. **Restart Home Assistant.** Wait for the interface to become available again.
3. **Set up HomeSentinel.** Click the second button and confirm the setup dialog. Skip this step when updating.

[![Open HomeSentinel in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=eingabe&repository=HomeSentinel&category=integration) [![Set up HomeSentinel in Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homesentinel)

**Repository not found?** Add `https://github.com/eingabe/HomeSentinel` as a custom repository of type **Integration**. Alternatively, [download the ZIP](https://github.com/eingabe/HomeSentinel/releases/download/v0.12.1/HomeSentinel-0.12.1.zip) and install manually.

## Installation and direct upgrade from 0.2.2 or later

1. Back up Home Assistant including /config/homesentinel.sqlite3 and store the backup outside the VM. Stop HA before making a standalone file copy of SQLite.
2. Extract the ZIP and copy only custom_components/homesentinel to /config/custom_components/homesentinel. Keep the existing database and integration entry. Restart HA and hard-refresh your browser.
3. For a new installation, add HomeSentinel under Settings → Devices & services. Target core version is 2026.12.2. Existing profiles and visits migrate automatically to schema 5. Replay starts with new observations. To revert, restore the previous files and database together.
4. Open /homesentinel as an administrator. The sidebar entry can be hidden in integration options. The panel remains reachable by URL and from general options.

## Configuration

Set scanner exclusions first. Minimum RSSI defaults to −90 dBm and alert threshold to −70 dBm. Each scanner can inherit or override both values. Scanner calibration accepts a 1 m reference, signal correction, path loss exponent and smoothing time. Defaults are −59 dBm, 0 dB correction, exponent 2 and 10 seconds. Distance is a rough estimate. Transmitter power, bodies, walls and antenna differences affect it.

Defaults are 60 seconds for scanner timeout, 120 seconds for global offline, 30 minutes for visit separation, 5 dB and 15 seconds for confirmed scanner changes, 5 minutes for dwell and event cooldown, 24 hours for return, 30 seconds for scanner failure and 7 days for learning. The initial offline interval after loading suppresses regular HA alerts. Long-running visits include brief gaps.

## Panel

Overview filters the latest 500 visits. Uncheck the latest-only option to see earlier visits. Devices includes retained addresses and profiles. Open Details to see the latest 1,000 visits with an option to load more, previous sightings, confirmed receiver and signal estimates. Edit the alias, description and category or enable an individual HA presence sensor. Clearing both text fields and selecting Unknown removes the profile. Ignored devices remain visible but do not produce regular HA events.

Events loads 500 entries at a time, including muted observations. Statistics includes hourly visit starts, daily reception counts and scanner status. Learning sessions are explained below. Night is 22:00–06:00 in the HA time zone. Daily summaries use UTC.

For Maps, upload a floor plan, set its width in metres or calibrate two points. Select a scanner, enable editing, tap or drag to place it, then save. Maps are shared through local storage on the HA host. Up to 12 rasterized plans and 6 MB of encoded data are supported. Select one address to see rings. Dashed limits illustrate ±6 dB, not a confidence interval. Heat shows reception at scanners, not a person's position. Load a time range for replay, up to 20,000 signal rows per request. Current calibration and interval settings apply.

## Automations and cards

Use the mode select entity with normal, away, night, learning, maintenance and disabled. Away and night offsets adjust alert thresholds. Regular alerts are muted during maintenance and until the scheduled end of learning. Disabled stops collection. Configure all notifications in HA. Listen for homesentinel_event and filter on event, category, source or mode. Payload also includes address, alias, previous, rssi and ts. Supported events are arrived, departed, new_device, unknown_device, returned, dwell, adapter_enter, adapter_leave, scanner_changed, scanner_online, scanner_offline, signal_high, signal_low, mode_changed and learning_finished. See the [German guide](README.de.md) for a YAML example.

Dashboard cards use type custom:homesentinel-card. Set entities to an array of sensor IDs or specify view as home, map, stats or events for an admin panel. Use HA sensors to remove even renamed or stale HomeSentinel sensors from the HA entity registry. Only manually added device sensors can be removed. Summary and scanner sensors are protected and previous HomeSentinel suppression settings are ignored. Navigation and filters stay visible while scrolling. Narrow filter bars scroll horizontally. Recreate device sensors from device details. Profiles, history, recorder data and references in automations stay unchanged. Automatic sensors report online and unknown addresses, scanner count, receptions per scanner and database size.

## Retention and privacy

SQLite contains plain local identifiers. Visits, events and learning summaries default to 30 days, signal history to 7 days at 30-second resolution, anonymous daily counts to 365 days. Settings are independent. Shorter retention deletes older records. Profiles and maps persist until removed. Data export includes profiles, settings and maps. Import merges profiles, replaces maps and optionally restores settings. Use a full HA backup for historical records. Clearing local data pauses collection. HA recorder, entity registry and backups remain separate. Diagnostic output contains counts and health only.

Address changes can split a device into multiple records. Company IDs may describe the payload vendor. Address type depends on the receiver. A scanner still reported as running may stop delivering measurements. This build has been tested with simulated data. Production hardware validation and Wi-Fi functionality remain outside this build.

## Map update 0.9.2

Upgrade directly from 0.8.2 using the steps above. Existing maps and settings are retained. Live and replay show category tags at the strongest mapped receiver with up to five tags per scanner and a scrollable device list. Tap a tag outside edit mode or select a list entry to isolate it. Clear selection returns to the overview. Last sightings uses the most recent 500 visits. Ignored devices are hidden by default.

Enable estimates only after calibrating your receivers and map scale. Estimates apply to Own profiles. One receiver gives rings for a selected device, two can yield alternative intersections, and three or more give an approximate fit with a heuristic uncertainty circle. Readings are grouped within ten seconds of the latest live sample or by replay interval. Poor geometry, inconsistent distances and off-map estimates revert to receiver tags. No external map provider is contacted.

## Learning sessions in 0.10.0

Start a fresh session after upgrading. You can pause, resume, extend by 24 hours at a time or stop. Regular alerts stay muted until the scheduled end of learning. Choose a previous session to compare results. Expand a device to see hourly reports, receivers and minimum, mean and maximum signal strength. Select multiple addresses to change their category while keeping names and notes. Export the results as JSON before deleting a completed session if you need a copy.

**A device can send 1,200 reports in 10 minutes during a single visit.** Overlapping receiver intervals count once toward estimated reception time. The configured visit gap separates visits. Resuming starts a new segment. A rotating Bluetooth address can create a new row.

Classification requires at least 24 hours of observation, including at least four hours each of daytime and night (22:00–06:00 HA local time). Pauses and periods without an available included scanner do not count toward coverage. “Night only” applies to the selected session. Classifications never assign profile categories automatically.

**One-day sessions from 0.12.1** If a short observation gap remains after one day, HomeSentinel continues measuring automatically, provided at least four hours each of daytime and night have been recorded. It stops as soon as it reaches 24 observed hours or the gap can no longer be filled within 15 minutes of the scheduled end. The panel shows the missing observation time and latest possible finish.

Regular events resume at the scheduled end. The mode stays `learning` during catch-up. Automations restricted to `normal` will only respond after the actual finish, when HomeSentinel switches to `normal` and emits `learning_finished`. For longer outages, extend the session by 24 hours before it ends. Completed sessions and incomplete legacy sessions stay unchanged.

**Upgrading from 0.9.2** Back up Home Assistant before updating and restart it afterwards. Earlier sessions retain their counters. Missing intervals cannot be reconstructed. Advanced options now allow separate retention periods for visits by own and known devices (0 means unlimited) and for scanner changes. Shortening retention deletes older data.

## Scanners

Open **HomeSentinel → Scanners** to see available Bluetooth receivers and previously configured sources. **Enabled** controls which scanners HomeSentinel uses. Excluded scanners remain selectable. This does not affect other Bluetooth integrations. Live readings show the number of addresses and strongest current signal per active receiver.

Expand **Thresholds and calibration** on any scanner. Minimum RSSI filters weak signals (default −90 dBm). The alert threshold controls the `signal_high` event (default −70 dBm). The summary includes the current mode offset. Adjust the reference signal, signal offset, attenuation and smoothing as needed. Clear a field to inherit its default.

Change several receivers and click **Save** once. HA reloads the integration, which may briefly interrupt the display. For global defaults, open **Settings → Devices & services → HomeSentinel → Configure**.

## Arrived and departed

In **Statistics**, set a date and time for **Start** and **Stop** and click **Show results**. Both minutes are included in browser local time. The default range is the last hour.

Devices appear when both arrival and confirmed departure fall within the selected period. Expand repeat stays for each device. The list shows scanners, last signal when available and duration through confirmed departure including the timeout. JSON exports all results. The overall statistics below are independent of this period.

Changing scanners or losing a scanner alone does not count as a departure. After a restart, devices already present cannot be identified as new arrivals reliably. From 0.12.0, complete stays are recorded independently of alert cooldown and follow event retention. Older results marked with an asterisk are reconstructed from retained event pairs and may be incomplete.
