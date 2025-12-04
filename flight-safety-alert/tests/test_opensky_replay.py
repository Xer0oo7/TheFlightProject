from src.data.opensky_client import load_sample_csv


def test_opensky_replay_loads():
    rows = list(load_sample_csv('sample_data/sample_flights.csv'))
    assert len(rows) > 0
    # ensure dataclass fields exist
    r = rows[0]
    assert hasattr(r, 'icao24')
    assert hasattr(r, 'latitude')
    assert hasattr(r, 'longitude')
