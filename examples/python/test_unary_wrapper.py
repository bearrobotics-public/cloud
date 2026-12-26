#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["grpcio", "requests"]
# ///
"""
Tests retry_on_disconnect against a stand-in server on this machine.
No robot, API key or generated protos are needed: ./test_unary_wrapper.py
"""
import unittest
from concurrent import futures
from unittest import mock

import grpc
from grpc import StatusCode

import unary_wrapper


class StandInRobot:
    """Queues every order it gets, and fails the first ones with the given status codes."""

    def __init__(self, *failures, accepts=True):
        self.failures = list(failures)
        self.accepts = accepts  # Is an order that fails queued all the same?
        self.orders = []

    def append_mission(self, request, context):
        failure = self.failures.pop(0) if self.failures else None
        if failure is None or self.accepts:
            self.orders.append(request)
        if failure is not None:
            context.abort(failure, "stand-in failure")
        return b"mission-%d" % len(self.orders)


class RetryOnDisconnectTest(unittest.TestCase):
    def send_one_order(self, robot):
        server = grpc.server(futures.ThreadPoolExecutor(1))
        server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(
            "test.API", {"AppendMission": grpc.unary_unary_rpc_method_handler(robot.append_mission)}),))
        port = server.add_insecure_port("127.0.0.1:0")
        server.start()
        self.addCleanup(server.stop, None)
        channel = grpc.insecure_channel(f"127.0.0.1:{port}")
        self.addCleanup(channel.close)
        stub_fn = channel.unary_unary("/test.API/AppendMission")
        with mock.patch.object(unary_wrapper, "get_credentials", return_value=None):
            return unary_wrapper.retry_on_disconnect(stub_fn, b"tray to table 7", None, backoff=0.01)

    def test_late_confirmation_does_not_become_a_second_mission(self):
        robot = StandInRobot(StatusCode.DEADLINE_EXCEEDED)
        with self.assertRaises(grpc.RpcError) as error:
            self.send_one_order(robot)
        self.assertEqual(error.exception.code(), StatusCode.DEADLINE_EXCEEDED)
        self.assertEqual(robot.orders, [b"tray to table 7"])

    def test_order_that_did_not_arrive_is_sent_again(self):
        for failure in (StatusCode.UNAVAILABLE, StatusCode.INTERNAL, StatusCode.UNAUTHENTICATED):
            with self.subTest(failure=failure.name):
                robot = StandInRobot(failure, accepts=False)
                self.assertEqual(self.send_one_order(robot), b"mission-1")
                self.assertEqual(robot.orders, [b"tray to table 7"])


if __name__ == "__main__":
    unittest.main()
