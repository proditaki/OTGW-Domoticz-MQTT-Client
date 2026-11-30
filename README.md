# OTGW-Domoticz-MQTT-Client

A Domoticz Python plugin that bridges MQTT/Home Assistant discovery topics from [Robert van den Breemen's OTGW-firmware](https://github.com/rvdbreemen/OTGW-firmware) into Domoticz devices.

## Requirements

- Domoticz with Python plugins enabled
- An OTGW MQTT publisher, such as OTGW-firmware
- Network access to the MQTT broker and optional OTGW HTTP API

## Installation

1. Copy this repository into your Domoticz plugins directory as `OTGW-Domoticz-MQTT-Client`.
2. Restart Domoticz or enable the Python plugin framework.
3. Add a new **OTGW MqttClient** hardware device.
4. Configure the broker address, broker port, optional credentials, OTGW address, discovery topic, and OTGW topic.

Default discovery and OTGW topics are `homeassistant` and `OTGW`.

## MQTT authentication

The plugin supports optional MQTT username/password authentication. Leave the username empty for an unauthenticated broker. Port `8883` uses the `MQTTS` transport setting.

## Supported discovery

The plugin discovers binary sensors, temperature sensors, percentages, pressure, water flow, counters, and climate setpoints advertised through Home Assistant MQTT discovery. Duplicate state topics are ignored.

## Troubleshooting

- Enable Domoticz debug logging and inspect the plugin log when a device is not discovered.
- Verify that broker subscriptions match `homeassistant/#` and the configured OTGW topic.
- Broker credentials must be valid for the MQTT broker's configured authentication mode.
- Climate discovery requires `temp_cmd_t` and a usable `temp_cmd_tpl`. Legacy OTGW templates may emit `TT=` or `SW=`; OTGW 2.0 SAT climate targets may send a bare numeric payload.

## Contributing

Keep MQTT and plugin callbacks defensive: MQTT payloads can contain text or invalid JSON, and discovery messages may omit optional fields.

## OTGW-firmware compatibility

This plugin is intended for [Robert van den Breemen's OTGW-firmware](https://github.com/rvdbreemen/OTGW-firmware) 1.x and 2.x releases that publish Home Assistant MQTT discovery data. It consumes discovery configs and MQTT state topics rather than the firmware's REST API.

- Match the broker address, port, username, password, discovery prefix, and MQTT top topic.
- Keep the OTGW firmware **MQTT Top Topic** at `OTGW` unless this plugin's OTGW topic setting is changed to the same custom value.
- Keep **HA discovery prefix** at `homeassistant` unless both sides are updated together.
- OTGW-firmware 1.x uses the ESP8266 stable line; 2.0 introduces ESP32-S3/OTGW32 support and additional climate/SAT entities.
- Retained discovery configs are required. The plugin works with JIT discovery once an OTGW value has been seen on the bus.
- The standard OTGW 2.0 SAT climate entity is supported when its discovery includes `temp_stat_t`, `temp_cmd_t`, and `temp_cmd_tpl`.

For recent OTGW-firmware releases, modern Domoticz's built-in **MQTT Auto Discovery Client Gateway** is the recommended integration path. This plugin remains useful for installations using the custom plugin and for environments that require this plugin's configuration model.
