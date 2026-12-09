from pathlib import Path
import json
import tempfile
import unittest

from App.Api import main


class Unit4ActivityDefaultsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = main.DB_PATH
        main.DB_PATH = Path(self.temp_dir.name) / "unit4-defaults.db"

    def tearDown(self) -> None:
        main.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def activity(self):
        with main.db() as connection:
            return connection.execute(
                "SELECT * FROM activities WHERE code = ?",
                (main.DEFAULT_ACTIVITY_CODE,),
            ).fetchone()

    def test_new_database_uses_unit4_topic_and_eight_steps(self) -> None:
        main.init_db()
        activity = self.activity()

        self.assertEqual(activity["topic"], main.DEFAULT_ACTIVITY_TOPIC)
        self.assertEqual(activity["objective"], main.DEFAULT_ACTIVITY_OBJECTIVE)
        self.assertEqual(json.loads(activity["steps_json"]), main.DEFAULT_ACTIVITY_STEPS)
        self.assertEqual(len(main.DEFAULT_ACTIVITY_STEPS), 8)

    def test_legacy_demo_is_migrated_to_unit4_defaults(self) -> None:
        main.init_db()
        with main.db() as connection:
            connection.execute(
                "UPDATE activities SET topic = ?, objective = ?, steps_json = ? WHERE code = ?",
                (
                    main.LEGACY_ACTIVITY_TOPIC,
                    main.LEGACY_ACTIVITY_OBJECTIVE,
                    json.dumps(main.LEGACY_ACTIVITY_STEPS, ensure_ascii=False),
                    main.DEFAULT_ACTIVITY_CODE,
                ),
            )

        main.init_db()
        activity = self.activity()

        self.assertEqual(activity["topic"], main.DEFAULT_ACTIVITY_TOPIC)
        self.assertEqual(activity["objective"], main.DEFAULT_ACTIVITY_OBJECTIVE)
        self.assertEqual(json.loads(activity["steps_json"]), main.DEFAULT_ACTIVITY_STEPS)

    def test_teacher_customization_is_not_overwritten(self) -> None:
        main.init_db()
        custom_topic = "교사가 정한 맞춤 탐구 질문"
        custom_objective = "교사가 정한 맞춤 학습 목표"
        custom_steps = ["맞춤 단계 1", "맞춤 단계 2"]
        with main.db() as connection:
            connection.execute(
                "UPDATE activities SET topic = ?, objective = ?, steps_json = ? WHERE code = ?",
                (
                    custom_topic,
                    custom_objective,
                    json.dumps(custom_steps, ensure_ascii=False),
                    main.DEFAULT_ACTIVITY_CODE,
                ),
            )

        main.init_db()
        activity = self.activity()

        self.assertEqual(activity["topic"], custom_topic)
        self.assertEqual(activity["objective"], custom_objective)
        self.assertEqual(json.loads(activity["steps_json"]), custom_steps)


if __name__ == "__main__":
    unittest.main()
