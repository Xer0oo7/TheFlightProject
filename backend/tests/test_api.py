import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import _json_safe  # noqa: E402
from app import app  # noqa: E402


class JsonSafeTests(unittest.TestCase):
    def test_numpy_scalars_are_converted(self):
        payload = {
            'value': np.float64(3.2),
            'flag': np.bool_(True),
            'array': np.array([1, 2, 3]),
        }

        safe = _json_safe(payload)

        self.assertIsInstance(safe['value'], float)
        self.assertIsInstance(safe['flag'], bool)
        self.assertEqual(safe['array'], [1, 2, 3])


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_state_endpoint_returns_json(self):
        response = self.client.get('/api/state')

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn('flights', payload)
        self.assertIn('conflicts', payload)
        self.assertIsInstance(payload['paused'], bool)
        self.assertIsInstance(payload['flight_count'], int)


if __name__ == '__main__':
    unittest.main()