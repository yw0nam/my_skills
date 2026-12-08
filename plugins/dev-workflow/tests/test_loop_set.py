"""loop-set behaviour, observed by running the CLI as a process."""

import unittest

from support import PluginCase, SKILLS


class SetLoopTest(PluginCase):
    def state_file(self):
        return self.state_dir / self.session_id

    def test_set_writes_state_and_prints_path_and_skills(self):
        proc = self.run_cli("loop")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.state_file().read_text().strip(), "loop")
        self.assertIn(str(self.loop_file), proc.stdout)
        for skill in SKILLS:
            self.assertIn(skill, proc.stdout)
        self.assertNotIn("BODY-MARKER", proc.stdout)

    def test_off_removes_state(self):
        self.set_loop()
        proc = self.run_cli("--off")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(self.state_file().exists())

    def test_missing_session_id_exits_2(self):
        proc = self.run_cli("loop", set_session=False)
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(proc.stderr.strip())
        self.assertFalse(self.state_file().exists())

    def test_missing_loop_file_exits_2(self):
        self.loop_file.unlink()
        proc = self.run_cli("loop")
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(proc.stderr.strip())
        self.assertFalse(self.state_file().exists())

    def test_loop_file_without_skills_line_exits_2(self):
        self.loop_file.write_text("---\n---\nbody\n", encoding="utf-8")
        proc = self.run_cli("loop")
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(self.state_file().exists())

    def test_loop_file_with_empty_skills_line_exits_2(self):
        self.loop_file.write_text("---\nskills:\n---\nbody\n", encoding="utf-8")
        proc = self.run_cli("loop")
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(self.state_file().exists())

    def test_invalid_loop_names_exit_2(self):
        for name in ("../x", "/abs"):
            with self.subTest(name=name):
                proc = self.run_cli(name)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(self.state_file().exists())

    def test_invalid_session_id_exits_2(self):
        proc = self.run_cli("loop", session_id="../neighbor")
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((self.xdg / "dev-workflow" / "neighbor").exists())

    def test_off_with_invalid_session_id_leaves_neighbour_file_intact(self):
        neighbour = self.xdg / "dev-workflow" / "neighbor"
        neighbour.write_text("keep\n", encoding="utf-8")
        proc = self.run_cli("--off", session_id="../neighbor")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(neighbour.read_text(), "keep\n")


if __name__ == "__main__":
    unittest.main()