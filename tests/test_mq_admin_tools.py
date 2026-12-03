import unittest
from unittest.mock import patch
import mq_admin_tools

class TestGuardedQueueCreation(unittest.TestCase):
    def test_disabled_by_default(self):
        result = mq_admin_tools.create_local_queue('QMGR2', 'ASWANTH.QUEUE')
        self.assertEqual(result['status'], 'DISABLED')

    def test_allowlist_blocks_unapproved_queue(self):
        result = mq_admin_tools.create_local_queue('QMGR2', 'ASWANTH.QUEUE', enabled=True, allowed_queues=['APP.QUEUE'])
        self.assertEqual(result['status'], 'BLOCKED')

    def test_invalid_queue_name_blocked(self):
        result = mq_admin_tools.create_local_queue('QMGR2', "Q'); DELETE QLOCAL('SYSTEM.*", enabled=True, allowed_queues=["Q'); DELETE QLOCAL('SYSTEM.*"])
        self.assertEqual(result['status'], 'BLOCKED')

    @patch('mq_admin_tools.subprocess.run')
    def test_success_response_parsed(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = 'AMQ8006: IBM MQ queue created.\n'
        run.return_value.stderr = ''
        result = mq_admin_tools.create_local_queue('QMGR2', 'APP.QUEUE', enabled=True, allowed_queues=['APP.QUEUE'])
        self.assertEqual(result['status'], 'CREATED')
        self.assertTrue(result['success'])

if __name__ == '__main__':
    unittest.main()
