from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from App.Api import main


class FourStudentRealtimeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = main.DB_PATH
        main.DB_PATH = Path(self.temp_dir.name) / "four-student-realtime.db"
        main.init_db()
        self.deployment_mode_patch = patch.object(main, "health_only_mode", return_value=False)
        self.deployment_mode_patch.start()
        self.client = TestClient(main.app)

    def tearDown(self) -> None:
        self.client.close()
        self.deployment_mode_patch.stop()
        main.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def login(self, number: int) -> dict:
        response = self.client.post(
            "/api/login",
            json={
                "activity_code": main.DEFAULT_ACTIVITY_CODE,
                "class_name": main.DEFAULT_ACTIVITY_CLASS,
                "name": f"TEST_USER_{number}",
                "group_no": 1,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def receive_message(self, socket, expected_content: str) -> dict:
        for _ in range(8):
            event = socket.receive_json()
            if event.get("type") == "message" and event["message"]["content"] == expected_content:
                return event
        self.fail("모든 연결에서 동일한 채팅 메시지를 받지 못했습니다.")

    def test_four_students_share_one_realtime_room(self) -> None:
        sessions = [self.login(number) for number in range(1, 5)]
        roles = [session["student"]["role"] for session in sessions]
        self.assertEqual(roles, main.ROLES)

        content = "FOUR_CLIENT_SYNC_CHECK"
        with ExitStack() as stack:
            sockets = [
                stack.enter_context(self.client.websocket_connect(f"/ws?token={session['token']}"))
                for session in sessions
            ]
            sockets[0].send_json({"type": "message", "content": content})
            received = [self.receive_message(socket, content) for socket in sockets]

        self.assertEqual(len(received), 4)
        self.assertTrue(all(event["message"]["sender"] == "TEST_USER_1" for event in received))


if __name__ == "__main__":
    unittest.main()
