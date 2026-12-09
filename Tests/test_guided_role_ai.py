"""안내형 역할 순환과 즉시 AI 질문의 서버 단위 검사."""

from __future__ import annotations

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from App.Api import main


class GuidedRoleAiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_db_path = main.DB_PATH
        main.DB_PATH = Path(self.temp_dir.name) / "guided-role.db"
        main.init_db()
        with main.db() as connection:
            self.activity_id = connection.execute(
                "SELECT id FROM activities WHERE code = 'SCIENCE6'"
            ).fetchone()[0]

    def tearDown(self) -> None:
        main.DB_PATH = self.old_db_path
        self.temp_dir.cleanup()

    def add_student(self, name: str, role: str, group_no: int = 1):
        with main.db() as connection:
            cursor = connection.execute(
                """INSERT INTO students
                (activity_id, name, group_no, role, session_token, created_at)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (self.activity_id, name, group_no, role, f"token-{name}", main.now_iso()),
            )
            return connection.execute("SELECT * FROM students WHERE id = ?", (cursor.lastrowid,)).fetchone()

    def add_message(self, student, content: str = "생각을 말했어요.", kind: str = "text") -> int:
        with main.db() as connection:
            cursor = connection.execute(
                """INSERT INTO messages
                (activity_id, group_no, sender_name, sender_role, kind, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    student["activity_id"], student["group_no"], student["name"],
                    student["role"], kind, content, main.now_iso(),
                ),
            )
            return cursor.lastrowid

    def test_only_current_role_text_advances_and_skips_missing_roles(self) -> None:
        leader = self.add_student("하늘", "이끄미")
        sharer = self.add_student("바다", "나누미")
        off_turn_id = self.add_message(sharer)
        with main.db() as connection:
            self.assertIsNone(main.advance_turn_for_message(connection, sharer, off_turn_id, "text"))
            self.assertEqual(main.ensure_group_turn(connection, self.activity_id, 1)["role"], "이끄미")

        file_id = self.add_message(leader, kind="file")
        with main.db() as connection:
            self.assertIsNone(main.advance_turn_for_message(connection, leader, file_id, "file"))

        leader_message_id = self.add_message(leader)
        with main.db() as connection:
            turn = main.advance_turn_for_message(connection, leader, leader_message_id, "text")
            self.assertEqual(turn["role"], "나누미")
            self.assertEqual(turn["studentName"], "바다")
            self.assertIsNone(main.advance_turn_for_message(connection, leader, leader_message_id, "text"))
            trigger_count = connection.execute(
                "SELECT COUNT(*) FROM ai_turn_triggers WHERE trigger_message_id = ?",
                (leader_message_id,),
            ).fetchone()[0]
            self.assertEqual(trigger_count, 1)

    def test_ai_failure_does_not_remove_student_message(self) -> None:
        leader = self.add_student("하늘", "이끄미")
        self.add_student("누리", "기록이")
        message_id = self.add_message(leader)
        with main.db() as connection:
            turn = main.advance_turn_for_message(connection, leader, message_id, "text")

        with patch.object(main, "create_auto_role_question", side_effect=RuntimeError("test failure")):
            asyncio.run(main.send_auto_role_question(turn["triggerMessageId"], "test-room"))

        with main.db() as connection:
            self.assertIsNotNone(connection.execute("SELECT 1 FROM messages WHERE id = ?", (message_id,)).fetchone())
            status = connection.execute(
                "SELECT status FROM ai_turn_triggers WHERE trigger_message_id = ?", (message_id,)
            ).fetchone()[0]
            self.assertEqual(status, "failed")

    def test_successful_ai_question_is_saved_only_once(self) -> None:
        leader = self.add_student("하늘", "이끄미")
        self.add_student("누리", "기록이")
        message_id = self.add_message(leader, "온도가 높으면 더 빨리 증발할 것 같아요.")
        with main.db() as connection:
            main.advance_turn_for_message(connection, leader, message_id, "text")

        fake_response = SimpleNamespace(output_text="기록이 누리님, 온도를 어떻게 비교해서 기록하면 좋을까요?")
        fake_client = SimpleNamespace(responses=SimpleNamespace(create=lambda **_: fake_response))
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}), patch.object(main, "OpenAI", return_value=fake_client):
            ai_message = main.create_auto_role_question(message_id)
            self.assertEqual(ai_message["kind"], "ai")
            with self.assertRaises(RuntimeError):
                main.create_auto_role_question(message_id)

        with main.db() as connection:
            ai_count = connection.execute(
                "SELECT COUNT(*) FROM messages WHERE kind = 'ai'"
            ).fetchone()[0]
            self.assertEqual(ai_count, 1)
            self.assertEqual(
                connection.execute(
                    "SELECT status FROM ai_turn_triggers WHERE trigger_message_id = ?", (message_id,)
                ).fetchone()[0],
                "completed",
            )

    def test_websocket_sends_turn_then_ai_question(self) -> None:
        fake_response = SimpleNamespace(output_text="기록이 누리님, 방금 나온 생각에서 무엇을 기록하면 좋을까요?")
        fake_client = SimpleNamespace(responses=SimpleNamespace(create=lambda **_: fake_response))
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "DEPLOYMENT_MODE": "full"}),
            patch.object(main, "OpenAI", return_value=fake_client),
            TestClient(main.app) as client,
        ):
            leader = client.post(
                "/api/login",
                json={
                    "activity_code": "SCIENCE6",
                    "class_name": "5학년 1반",
                    "name": "하늘",
                    "group_no": 1,
                },
            ).json()
            client.post(
                "/api/login",
                json={
                    "activity_code": "SCIENCE6",
                    "class_name": "5학년 1반",
                    "name": "누리",
                    "group_no": 1,
                },
            )
            with client.websocket_connect(f"/ws?token={leader['token']}") as socket:
                self.assertEqual(socket.receive_json()["type"], "presence")
                socket.send_json({"type": "message", "content": "온도가 높으면 더 빨리 증발할 것 같아요."})
                events = [socket.receive_json() for _ in range(3)]

        self.assertEqual([event["type"] for event in events], ["message", "turn", "message"])
        self.assertEqual(events[1]["currentTurn"]["role"], "기록이")
        self.assertEqual(events[2]["message"]["kind"], "ai")
        self.assertIn("누리", events[2]["message"]["content"])


if __name__ == "__main__":
    unittest.main()
