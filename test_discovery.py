import unittest

from discovery import get_discovery_fields


class DiscoveryTests(unittest.TestCase):
    def test_temperature_payload(self):
        fields = get_discovery_fields(
            "homeassistant/sensor/otgw/config",
            {
                "name": "Room temperature",
                "state_topic": "OTGW/sensors/temperature",
                "device_class": "temperature",
                "unit_of_measurement": "°C",
            },
        )
        self.assertEqual(fields["type"], "Temperature")
        self.assertEqual(fields["state_topic"], "OTGW/sensors/temperature")

    def test_binary_payload(self):
        fields = get_discovery_fields(
            "homeassistant/binary_sensor/flame/config",
            {"name": "Flame", "state_topic": "OTGW/flame"},
        )
        self.assertEqual(fields["type"], "Switch")

    def test_climate_payload(self):
        fields = get_discovery_fields(
            "homeassistant/climate/heating/config",
            {
                "name": "Heating",
                "temp_stat_t": "OTGW/heating/setpoint",
                "temp_cmd_t": "OTGW/command",
                "temp_cmd_tpl": "TT={{ value }}",
            },
        )
        self.assertEqual(fields["type"], "Climate")
        self.assertEqual(fields["command_topic"], "OTGW/command")

    def test_otgw2_sat_climate_payload(self):
        fields = get_discovery_fields(
            "homeassistant/climate/otgw/climate/config",
            {
                "name": "Thermostat",
                "temp_stat_t": "OTGW/value/otgw/sat/climate_target",
                "temp_cmd_t": "OTGW/set/otgw/sat/climate_target",
                "temp_cmd_tpl": "{{ value }}",
                "curr_temp_t": "OTGW/value/otgw/sat/climate_current",
            },
        )
        self.assertEqual(fields["type"], "Climate")
        self.assertEqual(fields["command_topic"], "OTGW/set/otgw/sat/climate_target")
        self.assertEqual(fields["command"], "")

    def test_otgw2_number_payload(self):
        fields = get_discovery_fields(
            "homeassistant/number/otgw/outside/config",
            {
                "name": "Outside temperature override",
                "stat_t": "OTGW/value/otgw/Toutside/override",
                "device_class": "temperature",
                "unit_of_measurement": "°C",
            },
        )
        self.assertEqual(fields["type"], "Temperature")

    def test_litre_per_minute_payload(self):
        fields = get_discovery_fields(
            "homeassistant/sensor/otgw/dhw/config",
            {
                "name": "DHW Flow",
                "state_topic": "OTGW/value/otgw/dhw_flowrate",
                "unit_of_measurement": "L/min",
            },
        )
        self.assertEqual(fields["type"], "Waterflow")

    def test_otgw179_temperature_override_payload(self):
        fields = get_discovery_fields(
            "homeassistant/sensor/otgw/troverride_override/config",
            {
                "name": "TrOverride Override",
                "state_topic": "OTGW/value/otgw/TrOverride/override",
            },
        )
        self.assertEqual(fields["type"], "Temperature")

    def test_otgw179_modulation_override_payload(self):
        fields = get_discovery_fields(
            "homeassistant/sensor/otgw/maxrelmodlevelsetting_override/config",
            {
                "name": "MaxRelModLevelSetting Override",
                "state_topic": "OTGW/value/otgw/MaxRelModLevelSetting/override",
            },
        )
        self.assertEqual(fields["type"], "Percentage")

    def test_incomplete_payload(self):
        self.assertIsNone(
            get_discovery_fields("homeassistant/sensor/config", {"name": "Missing topic"})
        )


if __name__ == "__main__":
    unittest.main()
