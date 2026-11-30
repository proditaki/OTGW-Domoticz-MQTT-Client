"""Helpers for converting MQTT discovery payloads into Domoticz devices."""


def get_discovery_fields(topic, data):
    """Return discovery fields or None when the payload is malformed."""
    if not isinstance(data, dict):
        return None

    if "dev" in data:
        state_topic = data.get("temp_stat_t") if "climate" in topic else data.get("stat_t")
        name = data.get("name")
    elif "climate" in topic:
        state_topic = data.get("temp_stat_t") or data.get("state_topic") or data.get("stat_t")
    else:
        state_topic = data.get("stat_t") or data.get("state_topic")
    name = data.get("name")

    if not state_topic or not name:
        return None

    is_binary = "binary_sensor" in topic
    is_climate = "climate" in topic
    override_parts = state_topic.rsplit("/", 2)
    override_label = ""
    if len(override_parts) == 3 and override_parts[-1].lower() == "override":
        override_label = override_parts[-2].lower()
    override_device_types = {
        "tset": "Temperature",
        "tsetch2": "Temperature",
        "troverride": "Temperature",
        "trset": "Temperature",
        "troverride2": "Temperature",
        "tdhwset": "Temperature",
        "maxtset": "Temperature",
        "maxrelmodlevelsetting": "Percentage",
    }

    if is_climate:
        command_topic = data.get("temp_cmd_t")
        command_template = str(data.get("temp_cmd_tpl", ""))
        if not command_topic:
            return None
        command = command_template.split("=", 1)[0].strip() if "=" in command_template else ""
        return {
            "name": str(name),
            "state_topic": str(state_topic),
            "type": "Climate",
            "command_topic": str(command_topic),
            "command": command,
        }

    if is_binary:
        device_type = "Switch"
    elif override_label in override_device_types:
        device_type = override_device_types[override_label]
    elif "TrSet" in topic:
        return None
    else:
        component = topic.split("/", 2)[1] if "/" in topic else ""
        device_class = data.get("device_class")
        unit = str(data.get("unit_of_measurement", ""))

        if component == "switch" or device_class == "switch":
            device_type = "Switch"
        elif component == "number":
            if device_class == "temperature" or unit.lower() in ("°c", "c"):
                device_type = "Temperature"
            elif unit == "%":
                device_type = "Percentage"
            elif unit.lower() == "bar":
                device_type = "Pressure"
            else:
                device_type = "Counter"
        elif device_class == "temperature" or unit.lower() in ("°c", "c"):
            device_type = "Temperature"
        elif device_class == "pressure" or unit.lower() == "bar":
            device_type = "Pressure"
        elif unit == "%" or device_class in ("humidity", "battery"):
            device_type = "Percentage"
        elif unit.lower() in ("l/min", "l/minute"):
            device_type = "Waterflow"
        elif unit:
            device_type = "Counter"
        else:
            device_type = "Counter"

    command_topic = data.get("cmd_t", "")
    command_template = str(data.get("cmd_tpl", ""))
    command = command_template.split("=", 1)[0].strip() if "=" in command_template else ""

    return {
        "name": str(name),
        "state_topic": str(state_topic),
        "type": device_type,
        "command_topic": str(command_topic),
        "command": command,
    }
