# Based on https://github.com/emontnemery/domoticz_mqtt_discovery
# version: 1.0.1
#
# Changelog
# 1.0.1: Aligned with PEP8 styleguide


import Domoticz
import time
import json
try:
    import os
except ImportError:
    Domoticz.Debug("Your Python environment is incomplete!")


class MqttClientSH2:
    def __init__(self, address, port, client_id, on_mqtt_connected_cb,
                 on_mqtt_disconnected_cb, on_mqtt_message_cb,
                 on_mqtt_subscribed_cb, username="", password=""):
        Domoticz.Debug("MqttClient::__init__")
        self.address = address
        self.port = str(port)
        self.username = username
        self.password = password
        self.client_id = client_id if client_id else self._generate_mqtt_client_id()
        self.on_mqtt_connected_cb = on_mqtt_connected_cb
        self.on_mqtt_disconnected_cb = on_mqtt_disconnected_cb
        self.on_mqtt_subscribed_cb = on_mqtt_subscribed_cb
        self.on_mqtt_message_cb = on_mqtt_message_cb
        self._connection = None
        self.isConnected = False
        self._open()

    def __str__(self):
        return str(self._connection) if self._connection is not None else "None"

    def _generate_mqtt_client_id(self):
        retval = 'Domoticz_' + str(int(time.time())) + '_'
        try:
            retval += ''.join(str(value) for value in os.urandom(4))
        except Exception:
            pass
        return retval

    def _open(self):
        Domoticz.Debug("MqttClient::open")
        if self._connection is not None:
            self.close()

        self.isConnected = False
        self._connection = Domoticz.Connection(
            Name=self.address,
            Transport="TCP/IP",
            Protocol="MQTTS" if self.port == "8883" else "MQTT",
            Address=self.address,
            Port=self.port
        )
        self._connection.Connect()

    def ping(self):
        if self._connection is None or not self.isConnected:
            self._open()
        else:
            self._connection.Send({'Verb': 'PING'})

    def publish(self, topic, payload, retain=0):
        if not topic:
            Domoticz.Error("Cannot publish to an empty MQTT topic")
            return
        if not isinstance(payload, (str, bytes, bytearray)):
            payload = str(payload)
        if isinstance(payload, str):
            payload = bytearray(payload, 'utf-8')

        Domoticz.Debug("MqttClient::publish {}".format(topic))
        if self._connection is None or not self.isConnected:
            Domoticz.Debug("MQTT publish queued after reconnection")
            self._open()
        else:
            self._connection.Send({
                'Verb': 'PUBLISH',
                'Topic': topic,
                'Payload': payload,
                'Retain': retain
            })

    def subscribe(self, topics):
        subscriptionlist = [{'Topic': topic, 'QoS': 0}
                            for topic in topics if topic]
        if not subscriptionlist:
            return
        if self._connection is None or not self.isConnected:
            self._open()
        else:
            self._connection.Send({'Verb': 'SUBSCRIBE',
                                   'Topics': subscriptionlist})

    def close(self):
        Domoticz.Debug("MqttClient::close")
        if self._connection is not None and self._connection.Connected():
            self._connection.Send({'Verb': 'DISCONNECT'})
            self._connection.Disconnect()
        self._connection = None
        self.isConnected = False

    def onConnect(self, Connection, Status, Description):
        if self._connection != Connection:
            return

        if Status == 0:
            Domoticz.Log("Connected to MQTT Server: {}:{}".format(
                Connection.Address, Connection.Port))
            connect = {'Verb': 'CONNECT', 'ID': self.client_id}
            if self.username:
                connect['Username'] = self.username
                connect['Password'] = self.password
            self._connection.Send(connect)
        else:
            Domoticz.Error("Failed to connect to: {}:{}, Description: {}".format(
                Connection.Address, Connection.Port, Description))

    def onDisconnect(self, Connection):
        if self._connection != Connection:
            return
        Domoticz.Error("Disconnected from MQTT Server: {}:{}".format(
            Connection.Address, Connection.Port))
        self.close()
        if self.on_mqtt_disconnected_cb is not None:
            self.on_mqtt_disconnected_cb()

    def onHeartbeat(self):
        if self._connection is None or not self.isConnected:
            Domoticz.Debug("MqttClient::Reconnecting")
            self._open()
        else:
            self.ping()

    def onMessage(self, Connection, Data):
        if self._connection != Connection:
            return

        topic = Data.get('Topic', '')
        payload = Data['Payload'].decode('utf-8') if 'Payload' in Data else ''

        if Data.get('Verb') == "CONNACK":
            self.isConnected = True
            if self.on_mqtt_connected_cb is not None:
                self.on_mqtt_connected_cb()
        elif Data.get('Verb') == "SUBACK":
            if self.on_mqtt_subscribed_cb is not None:
                self.on_mqtt_subscribed_cb()
        elif Data.get('Verb') == "PUBLISH":
            if self.on_mqtt_message_cb is not None:
                try:
                    message = json.loads(payload)
                except (ValueError, TypeError):
                    message = payload
                self.on_mqtt_message_cb(topic, message)
