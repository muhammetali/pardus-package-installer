"""Paket Kurucu yardımcısının (src/Actions.py) çıkış kodu sözleşmesi.

Paket işlemi çalıştırılmaz: APT çağrısı ve kilit denetimi taklit edilir,
yardımcının kendi argüman/boyut denetimleri ve çıkış yolu gerçek koddur.

Kullanım:  python3 pi-actions-exit-test.py /yol/src/Actions.py
"""
import contextlib
import io
import os
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = os.path.abspath(sys.argv.pop(1))


class ActionsExitCode(unittest.TestCase):
    def setUp(self):
        handle, self.deb = tempfile.mkstemp(suffix=".deb")
        os.write(handle, b"x" * 64)
        os.close(handle)
        self.addCleanup(os.unlink, self.deb)

    def arguments(self, action, size=64):
        return [action, "fixture"] if action == "remove" else [action, self.deb, str(size)]

    def run_helper(self, arguments, apt_status=0, locked=False):
        with patch.object(sys, "argv", [SCRIPT, *arguments]), \
                patch("apt_pkg.init_system"), \
                patch("apt_pkg.pkgsystem_lock", side_effect=SystemError("busy") if locked else None), \
                patch("apt_pkg.pkgsystem_unlock"), \
                patch("subprocess.call", return_value=apt_status) as command, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                runpy.run_path(SCRIPT, run_name="__main__")
            except SystemExit as result:
                status = result.code or 0
            else:
                status = 0
        return status, command

    def test_apt_failure_is_returned_for_every_action(self):
        for action in ("install", "reinstall", "downgrade", "remove"):
            with self.subTest(action=action):
                status, command = self.run_helper(self.arguments(action), apt_status=100)
                command.assert_called_once()
                self.assertEqual(status, 100)

    def test_successful_apt_commands_exit_successfully(self):
        for action in ("install", "reinstall", "downgrade", "remove"):
            with self.subTest(action=action):
                status, command = self.run_helper(self.arguments(action))
                command.assert_called_once()
                self.assertEqual(status, 0)

    def test_lock_failure_keeps_code_1_and_does_not_start_apt(self):
        status, command = self.run_helper(self.arguments("install"), locked=True)
        self.assertEqual(status, 1)
        command.assert_not_called()

    def test_invalid_arguments_keep_code_2(self):
        for arguments in ([], ["install"], ["unknown", "fixture"], ["remove"]):
            with self.subTest(arguments=arguments):
                status, command = self.run_helper(arguments)
                self.assertEqual(status, 2)
                command.assert_not_called()

    def test_changed_package_file_keeps_code_3(self):
        for action in ("install", "reinstall", "downgrade"):
            with self.subTest(action=action):
                status, command = self.run_helper(self.arguments(action, size=63))
                self.assertEqual(status, 3)
                command.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
