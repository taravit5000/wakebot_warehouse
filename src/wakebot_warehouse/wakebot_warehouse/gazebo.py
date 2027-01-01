"""Talks to the open warehouse: add a box, take it away, put something at another place. For your tests and your own ideas."""

import math
import time

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.empty_pb2 import Empty
from gz.msgs10.entity_factory_pb2 import EntityFactory
from gz.msgs10.entity_pb2 import Entity
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.scene_pb2 import Scene
from gz.transport13 import Node

WORLD = "/world/warehouse"


class Gazebo:
    """Listens to Gazebo and asks it things, from one program.

    The Python library of Gazebo keeps Python busy while it waits for an answer. One message that arrives in this moment
    blocks the answer, and the question fails after its time limit. So we stop listening for a moment while we ask.
    """

    def __init__(self):
        self.node, self.ears = Node(), {}

    def listen(self, kind, topic, callback):
        self.ears[topic] = (kind, callback)
        self.node.subscribe(kind, topic, callback)

    def request(self, service, message, kind, answer=Boolean, ms=5000):
        """Gives (True, the answer), or (False, something empty) when nobody answered in time."""
        for topic in self.ears:
            self.node.unsubscribe(topic)
        if self.ears:
            time.sleep(0.02)  # a message that is on its way can still come in
        reply = self.node.request(service, message, kind, answer, ms)
        for topic, (what, callback) in self.ears.items():
            self.node.subscribe(what, topic, callback)
        return reply


class Warehouse(Gazebo):
    def __init__(self, folder, preset="balanced"):
        """folder: the folder of the map, for example src/wakebot_warehouse/maps/easy"""
        super().__init__()
        self.folder, self.preset = folder, preset

    def ask(self, service, message, kind):
        ok, answer = self.request(f"{WORLD}/{service}", message, kind)
        return ok and answer.data

    def names(self):
        """The names of all things in the warehouse."""
        ok, scene = self.request(f"{WORLD}/scene/info", Empty(), Empty, Scene)
        return {m.name for m in scene.model} if ok else set()

    def add_box(self, size, name, x, y, z=0.0, yaw=0.0):
        """size: S, M or L. x, y in metres, yaw in rad."""
        from .sdf import (
            new_box,  # only now: it loads everything that draws the warehouse
        )

        m = EntityFactory(sdf=new_box(self.folder, size, name, x, y, z, yaw, self.preset))
        return self.ask("create", m, EntityFactory)

    def remove(self, name):
        return self.ask("remove", Entity(name=name, type=Entity.MODEL), Entity)

    def move(self, name, x, y, z, yaw=0.0):
        m = Pose(name=name)
        m.position.x, m.position.y, m.position.z = x, y, z
        m.orientation.z, m.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        return self.ask("set_pose", m, Pose)
