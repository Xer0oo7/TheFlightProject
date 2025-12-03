# Contributing to Flight Safety Alert

Thank you for considering contributing to the Flight Safety Alert project! We welcome contributions of all kinds.

## Code of Conduct

Be respectful and constructive in all interactions with other contributors.

## How to Contribute

### 1. Report Bugs

If you find a bug, please create an issue with:
- Clear description of the bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- Your environment (OS, Python version, etc.)

### 2. Suggest Enhancements

We welcome feature suggestions! Please provide:
- Clear description of the feature
- Motivation and use cases
- Possible implementation approach

### 3. Submit Code Changes

#### Prerequisites

- Python 3.10+
- Git
- Familiarity with the project structure

#### Development Setup

```bash
# Clone repository
git clone https://github.com/Xer0oo7/TheFlightProject.git
cd flight-safety-alert

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install development dependencies
pip install -r requirements.txt
pip install pytest pytest-cov flake8 black isort

# Start MySQL (if modifying DB code)
docker-compose up -d mysql
```

#### Making Changes

1. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes with clear, descriptive commits:
   ```bash
   git commit -m "Add feature: description"
   ```

3. Follow code style guidelines:
   ```bash
   # Format code
   black src tests --line-length=120
   isort src tests --profile black

   # Check for linting issues
   flake8 src tests --max-line-length=120
   ```

4. Write or update tests:
   ```bash
   # Run tests
   pytest tests/ -v --cov=src

   # Tests must have >80% coverage
   ```

5. Update documentation if needed (README.md, docstrings, etc.)

6. Push to your fork and submit a Pull Request

### Code Style Guidelines

#### Python Style

- Follow PEP 8 style guide
- Use 120 character line length
- Use type hints where practical
- Include docstrings for all functions and classes

#### Example Function:

```python
def great_circle_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points on Earth.

    Uses the Haversine formula for calculation.

    Args:
        lat1: Latitude of point 1 in degrees (-90 to 90)
        lon1: Longitude of point 1 in degrees (-180 to 180)
        lat2: Latitude of point 2 in degrees
        lon2: Longitude of point 2 in degrees

    Returns:
        Distance in kilometers

    Raises:
        ValueError: If coordinates are out of valid range
    """
    # Implementation here
    pass
```

### Testing Requirements

All pull requests must:

1. **Pass all tests**: `pytest tests/ -v`
2. **Maintain coverage**: >80% code coverage
3. **Pass linting**: `flake8 src tests --max-line-length=120`
4. **Include new tests**: New features should include corresponding test cases

#### Writing Tests

```python
"""Test module for new feature."""

import pytest
from src.module import function_to_test


@pytest.fixture
def sample_data():
    """Fixture with test data."""
    return {"key": "value"}


def test_function_basic(sample_data):
    """Test basic functionality."""
    result = function_to_test(sample_data)
    assert result is not None


def test_function_edge_case():
    """Test edge case."""
    result = function_to_test({})
    assert result == expected_value
```

### Documentation

- Keep README.md up to date
- Update docstrings in code
- Add examples for new features
- Document any new environment variables
- Include diagrams where helpful

### Commit Message Guidelines

Write clear, descriptive commit messages:

```
Add feature: [brief description]

[Longer explanation of why this change is needed and what it does]

- Specific change 1
- Specific change 2

Closes #[issue number]
```

### Pull Request Process

1. Fork the repository
2. Create your feature branch
3. Make your changes following style guidelines
4. Write/update tests
5. Ensure all tests pass and coverage is >80%
6. Update documentation
7. Push to your fork
8. Create a Pull Request with clear description

PR Description should include:
- What does this PR do?
- Why is it needed?
- How was it tested?
- Any breaking changes?
- Related issues/PRs

### Review Process

- Code reviews are collaborative
- Be open to feedback
- Respond to reviewer comments
- Re-request review after addressing feedback

## Project Areas

### High Priority

- Model accuracy improvements
- Performance optimization
- Better error handling
- Documentation enhancements

### Medium Priority

- Additional test coverage
- Code refactoring
- UI improvements
- New features

### Low Priority

- Code cleanup
- Minor documentation updates
- Dependencies updates

## Questions?

Feel free to:
- Open an issue for discussion
- Comment on relevant issues
- Ask in pull request reviews

## Recognition

Contributors will be recognized in:
- CONTRIBUTORS file
- GitHub contributors page
- Release notes

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

Thank you for contributing to Flight Safety Alert! 🙏
