"""Standalone test runner for calculation tests.

This script can be run directly without pytest:
    python tests/run_calculation_tests.py

Or use pytest for better output:
    pytest tests/test_calculation.py -v
"""

import sys
import os

# Add parent directory to path so we can import src
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Now run the tests
if __name__ == "__main__":
    import pytest
    
    # Get the directory of this script
    test_dir = os.path.dirname(os.path.abspath(__file__))
    test_file = os.path.join(test_dir, 'test_calculation.py')
    
    # Run pytest on the test file
    sys.exit(pytest.main([test_file, '-v', '--tb=short']))