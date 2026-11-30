from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template
from ansible_collections.nextcloud.admin.plugins.action.run_occ import ActionModule
import os
import unittest
from unittest.mock import patch, MagicMock


class TestRunOccActionPlugin(unittest.TestCase):

    def _run(self, args, task_vars):
        task = MagicMock()
        task.args = args
        task.action = "nextcloud.admin.run_occ"
        templar = Templar(loader=DataLoader(), variables=task_vars)
        plugin = ActionModule(
            task=task,
            connection=MagicMock(),
            play_context=MagicMock(),
            loader=DataLoader(),
            templar=templar,
            shared_loader_obj=MagicMock(),
        )
        with patch.object(
            ActionModule, "_execute_module", return_value={}
        ) as mock_exec:
            plugin.run(task_vars=task_vars)
        return mock_exec.call_args.kwargs["module_args"]

    def test_templated_nextcloud_path_from_task_vars(self):
        module_args = self._run(
            args={"command": "status --output=json"},
            task_vars={
                "nextcloud_webroot": "/var/www/html",
                "nextcloud_path": trust_as_template("{{ nextcloud_webroot }}"),
            },
        )
        self.assertEqual(module_args["nextcloud_path"], "/var/www/html")

    def test_templated_php_runtime_from_task_vars(self):
        module_args = self._run(
            args={"command": "status --output=json"},
            task_vars={
                "nextcloud_php_runtime": trust_as_template("{{ nc_php }}"),
                "nc_php": "php8.3",
            },
        )
        self.assertEqual(module_args["php_runtime"], "php8.3")

    def test_nextcloud_path_from_task_args_is_unchanged(self):
        module_args = self._run(
            args={"command": "status", "nextcloud_path": "/opt/nextcloud"},
            task_vars={"nextcloud_path": "/ignored"},
        )
        self.assertEqual(module_args["nextcloud_path"], "/opt/nextcloud")

    @patch.dict(os.environ, {}, clear=True)
    def test_no_nextcloud_path_is_removed_from_module_args(self):
        module_args = self._run(
            args={"command": "status"},
            task_vars={},
        )
        self.assertNotIn("nextcloud_path", module_args)


if __name__ == "__main__":
    unittest.main()
