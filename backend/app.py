"""
Flight Conflict Detection - Flask API Server
Serves flight data and conflict detection results to the React frontend.
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from engine import SimulationManager

app = Flask(__name__)
CORS(app)

sim = SimulationManager()


@app.route("/api/state", methods=["GET"])
def get_state():
    """Get current simulation state: flights + conflicts."""
    return jsonify(sim.get_state())


@app.route("/api/pause", methods=["POST"])
def toggle_pause():
    """Toggle simulation pause."""
    paused = sim.toggle_pause()
    return jsonify({"paused": paused})


@app.route("/api/speed", methods=["POST"])
def set_speed():
    """Set simulation speed multiplier."""
    data = request.get_json()
    multiplier = data.get("speed", 1.0)
    sim.set_speed(multiplier)
    return jsonify({"speed": sim.speed_multiplier})


@app.route("/api/reset", methods=["POST"])
def reset():
    """Reset simulation."""
    sim.reset()
    return jsonify({"status": "reset"})


@app.route("/api/config", methods=["GET"])
def get_config():
    """Return engine configuration constants."""
    return jsonify({
        "origin_lat": 40.6413,
        "origin_lon": -73.7781,
        "horiz_thresh_m": 9260.0,
        "vert_thresh_m": 305.0,
        "horizon_s": 600.0,
        "r_earth": 6371000.0,
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
