from threading import Event
import unittest

from fastapi.testclient import TestClient

from alarm_clock.api import create_app
from alarm_clock.core import Alarm
from alarm_clock.service import AlarmService


class AlarmApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app(AlarmService()))

    def test_health_returns_response_envelope(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True, "data": {"status": "ok"}, "error": None})

    def test_creates_and_lists_relative_alarm(self) -> None:
        create_response = self.client.post(
            "/alarms",
            json={"duration": "10m", "message": "Tea"},
        )

        self.assertEqual(create_response.status_code, 201)
        created_body = create_response.json()
        self.assertTrue(created_body["success"])
        created_alarm = created_body["data"]["alarm"]
        self.assertEqual(created_alarm["message"], "Tea")
        self.assertEqual(created_alarm["status"], "scheduled")
        self.assertGreater(created_alarm["remaining_seconds"], 0)

        list_response = self.client.get("/alarms")

        self.assertEqual(list_response.status_code, 200)
        alarms = list_response.json()["data"]["alarms"]
        self.assertEqual(len(alarms), 1)
        self.assertEqual(alarms[0]["id"], created_alarm["id"])

    def test_gets_one_alarm(self) -> None:
        create_response = self.client.post("/alarms", json={"duration": "5m"})
        alarm_id = create_response.json()["data"]["alarm"]["id"]

        get_response = self.client.get(f"/alarms/{alarm_id}")

        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.json()["data"]["alarm"]["id"], alarm_id)

    def test_cancels_alarm(self) -> None:
        create_response = self.client.post("/alarms", json={"duration": "5m", "message": "Cancel me"})
        alarm_id = create_response.json()["data"]["alarm"]["id"]

        delete_response = self.client.delete(f"/alarms/{alarm_id}")

        self.assertEqual(delete_response.status_code, 200)
        cancelled_alarm = delete_response.json()["data"]["alarm"]
        self.assertEqual(cancelled_alarm["id"], alarm_id)
        self.assertEqual(cancelled_alarm["status"], "cancelled")

    def test_missing_alarm_returns_known_error(self) -> None:
        response = self.client.get("/alarms/99")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "alarm_not_found")
        self.assertFalse(response.json()["success"])

    def test_rejects_ambiguous_create_request(self) -> None:
        response = self.client.post(
            "/alarms",
            json={"time": "07:30", "duration": "10m"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_request")

    def test_rejects_invalid_duration(self) -> None:
        response = self.client.post("/alarms", json={"duration": "10 minutes"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_alarm_time")

    def test_openapi_documents_alarm_routes(self) -> None:
        response = self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        openapi = response.json()
        self.assertEqual(openapi["info"]["title"], "Alarm Clock API")
        self.assertIn("/alarms", openapi["paths"])
        self.assertEqual(openapi["paths"]["/alarms"]["post"]["summary"], "Create an alarm")
        self.assertIn("clockTime", openapi["paths"]["/alarms"]["post"]["requestBody"]["content"]["application/json"]["examples"])
        self.assertIn("404", openapi["paths"]["/alarms/{alarm_id}"]["get"]["responses"])

    def test_api_scheduler_triggers_due_alarm_handler(self) -> None:
        alarm_rang = Event()
        rang_alarms: list[Alarm] = []

        def on_alarm(alarm: Alarm) -> None:
            rang_alarms.append(alarm)
            alarm_rang.set()

        with TestClient(create_app(AlarmService(), on_alarm=on_alarm)) as client:
            response = client.post("/alarms", json={"duration": "1s", "message": "Ring"})

            self.assertEqual(response.status_code, 201)
            self.assertTrue(alarm_rang.wait(timeout=2))

        self.assertEqual(len(rang_alarms), 1)
        self.assertEqual(rang_alarms[0].message, "Ring")
        self.assertEqual(rang_alarms[0].status, "ringing")


if __name__ == "__main__":
    unittest.main()
