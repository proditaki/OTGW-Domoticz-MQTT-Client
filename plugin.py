"""
<plugin key="OTGWMqttClient" name="OTGW MqttClient" version="1.0.0">
    <params>
        <param field="Address" label="MQTT Server address" width="300px" required="true" default="127.0.0.1"/>
        <param field="Port" label="MQTT Server Port" width="300px" required="true" default="1883"/>
        <param field="Username" label="Username" width="300px"/>
        <param field="Password" label="Password" width="300px" default="" password="true"/>
        <param field="Mode1" label="OTGW Server address" width="300px" required="true" default="192.168.2.6"/>
        <param field="Mode2" label="discovery topic" width="300px" required="true" default="homeassistant"/>
        <param field="Mode3" label="OTGW topic" width="300px" required="true" default="OTGW"/>
    </params>
</plugin>
"""
import Domoticz

from discovery import get_discovery_fields
from mqtt import MqttClientSH2


class BasePlugin:
    # MQTT settings
    mqttClient = None

    def __init__(self):
        return

    def onStart(self):
        self.base_topic = Parameters['Mode2'].strip()
        self.otgw_topic = Parameters['Mode3'].strip()
        self.otgwserveraddress = Parameters['Mode1'].strip()
        self.mqttserveraddress = Parameters['Address'].strip()
        self.mqttserverport = str(Parameters['Port']).strip()
        self.mqttusername = Parameters.get('Username', '').strip()
        self.mqttpassword = Parameters.get('Password', '')

        self.mqttClient = MqttClientSH2(
            self.mqttserveraddress,
            self.mqttserverport,
            "",
            self.onMQTTConnected,
            self.onMQTTDisconnected,
            self.onMQTTPublish,
            self.onMQTTSubscribed,
            self.mqttusername,
            self.mqttpassword
        )

        Domoticz.Debug("Started Heartbeat")
        Domoticz.Heartbeat(10)
 
    def createDevices(self):
        Domoticz.Debug("Filler")

    def getConfigItem(self, Key=None, Default=None):
        try:
            config = Domoticz.Configuration()
            if Key is not None:
                return config.get(Key, Default)
            return config
        except Exception as inst:
            Domoticz.Error("Domoticz.Configuration read failed: '{}'".format(inst))
            return {} if Key is None else Default

    def setConfigItem(self, Key=None, Value=None):
        try:
            config = Domoticz.Configuration()
            if Key is not None:
                config[Key] = Value
            else:
                config = Value
            Domoticz.Configuration(config)
            return config
        except Exception as inst:
            Domoticz.Error("Domoticz.Configuration operation failed: '{}'".format(inst))
            return {}

    def onDeviceRemoved(self, Unit):
        unit = str(Unit)
        Domoticz.Debug('Device Removed: {}'.format(Unit))
        config = self.getConfigItem()
        for key in (unit, unit + 'top', unit + 'cmd'):
            config.pop(key, None)
        self.setConfigItem(Value=config)

    def onStop(self):
        Domoticz.Debug("Stopping")
        if self.mqttClient is not None:
            self.mqttClient.close()

    def onConnect(self, Connection, Status, Description):
       if self.mqttClient is not None:
        self.mqttClient.onConnect(Connection, Status, Description)

    def onDisconnect(self, Connection):
       if self.mqttClient is not None:
        self.mqttClient.onDisconnect(Connection)

    def onMessage(self, Connection, Data):
       if self.mqttClient is not None:
        self.mqttClient.onMessage(Connection, Data)

    def onHeartbeat(self):
        if self.mqttClient is not None:
            try:
                if (self.mqttClient._connection is None) or (not self.mqttClient.isConnected):
                    Domoticz.Debug("Reconnecting")
                    self.mqttClient._open()
                else:
                    self.mqttClient.ping()
            except Exception as e:
                Domoticz.Error(str(e))


    def firstFreeUnit(self, is_climate=False):
        last_unit = 255 if is_climate else 254
        for unit in range(1, last_unit + 1):
            if unit not in Devices:
                return unit
        return -1

    def onMQTTConnected(self):
       if self.mqttClient is not None:
        self.mqttClient.subscribe([self.base_topic + '/#'])
        self.mqttClient.subscribe([self.otgw_topic + '/#'])

    def onMQTTDisconnected(self):
        Domoticz.Debug("onMQTTDisconnected")

    def onMQTTSubscribed(self):
        Domoticz.Debug("onMQTTSubscribed")

    def onMQTTPublish(self, topic, message): # process incoming MQTT statuses
        if '/config' not in topic:
            config = self.getConfigItem()
            for unit_key, state_topic in config.items():
                if not str(unit_key).isdigit():
                    continue
                if topic != state_topic:
                    continue

                unit = int(unit_key)
                if unit not in Devices:
                    continue

                s_value = str(message)
                n_value = 0
                if s_value.upper() in ('ON', 'TRUE', '1'):
                    s_value = '100'
                    n_value = 1
                elif s_value.upper() in ('OFF', 'FALSE', '0'):
                    s_value = '0'
                    n_value = 0

                if Devices[unit].sValue != s_value:
                    Devices[unit].Update(n_value, s_value)
                return
            return

        fields = get_discovery_fields(topic, message)
        if fields is None:
            Domoticz.Debug('Ignoring incomplete or unsupported discovery message: {}'.format(topic))
            return

        state_topic = fields['state_topic']
        device_name = fields['name']
        config = self.getConfigItem()

        for unit_key, mapped_topic in config.items():
            if str(unit_key).isdigit() and mapped_topic == state_topic:
                Domoticz.Debug('Device already exists: {}'.format(device_name))
                return

        device_type = fields['type']
        free_unit = self.firstFreeUnit(is_climate=(device_type == 'Climate'))
        if free_unit == -1:
            if not getattr(self, '_device_limit_logged', False):
                Domoticz.Error('Domoticz device limit reached; skipping additional discovery devices')
                self._device_limit_logged = True
            return

        Domoticz.Debug('Creating Device {}'.format(device_name))

        if device_type in ('Percentage', 'Waterflow', 'Pressure', 'Temperature', 'Switch'):
            Domoticz.Device(
                Name=device_name,
                Used=0,
                Unit=free_unit,
                TypeName=device_type,
                Description=state_topic
            ).Create()
        elif device_type == 'Counter':
            Domoticz.Device(
                Name=device_name,
                Unit=free_unit,
                Type=243,
                Subtype=31,
                Used=0,
                Description=state_topic,
                Options={'Custom': '1;#'}
            ).Create()
        elif device_type == 'Climate':
            Domoticz.Device(
                Name=device_name,
                Unit=free_unit,
                Type=242,
                Subtype=1,
                Used=0,
                Description=state_topic
            ).Create()
            self.setConfigItem(str(free_unit) + 'top', fields['command_topic'])
            self.setConfigItem(str(free_unit) + 'cmd', fields['command'])
        else:
            Domoticz.Debug('Unknown device type: {}'.format(device_type))
            return

        if fields['command_topic']:
            self.setConfigItem(str(free_unit) + 'top', fields['command_topic'])
            self.setConfigItem(str(free_unit) + 'cmd', fields['command'])
        self.setConfigItem(str(free_unit), state_topic)

    def onCommand(self, Unit, Command, Level, Hue):
        Domoticz.Debug("Command: Unit: {0}; Command {1}; Level {2}; Hue {3}".format(
            Unit, Command, Level, Hue))

        cmdTopic = self.getConfigItem(str(Unit) + 'top', '')
        cmdCommand = self.getConfigItem(str(Unit) + 'cmd', '')
        if not cmdTopic:
            Domoticz.Debug("No MQTT command topic configured for Unit {}".format(Unit))
            return

        value = str(Level)
        if Command.upper() in ('ON', 'OFF'):
            value = '1' if Command.upper() == 'ON' else '0'
        payload = cmdCommand + '=' + value if cmdCommand else value
        self.mqttClient.publish(cmdTopic, payload)
        
        return #something wrong with the MQTT Topic


global _plugin
_plugin = BasePlugin()

def onStart():
    global _plugin
    _plugin.onStart()

def onStop():
    global _plugin
    _plugin.onStop()

def onHeartbeat():
    global _plugin
    _plugin.onHeartbeat()

def onCommand(Unit, Command, Level, Hue):
    global _plugin
    _plugin.onCommand(Unit, Command, Level, Hue)

def onConnect(Connection, Status, Description):
    global _plugin
    _plugin.onConnect(Connection, Status, Description)

def onDisconnect(Connection):
    global _plugin
    _plugin.onDisconnect(Connection)

def onMessage(Connection, Data):
    global _plugin
    _plugin.onMessage(Connection, Data)


def onDeviceRemoved(Unit):
    global _plugin
    _plugin.onDeviceRemoved(Unit)
