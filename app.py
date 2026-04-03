import os
import signal
import socket
import subprocess
import time
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, url_for

from analyzer import analyze_url
from db import add_history, delete_history, get_history, init_db_for_app
from obfuscator import ObfuscationError, deobfuscate_url, is_valid_url, obfuscate_url


load_dotenv()


def _free_port():
    """Kill macOS AirPlay Receiver using port 5000 to free it."""
    try:
        result = subprocess.run(
            ["lsof", "-i", "tcp:5000"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.stdout:
            for line in result.stdout.strip().split("\n")[1:]:
                parts = line.split()
                if len(parts) > 1:
                    pid = parts[1]
                    try:
                        os.kill(int(pid), signal.SIGTERM)
                        time.sleep(0.5)
                        os.kill(int(pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass


def _resolve_runtime_port():
    """Find an available port; default to 5000 unless occupied."""
    _free_port()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 5000))
        sock.close()
        return 5000
    except OSError:
        return 5001


def create_app():
    app = Flask(__name__)

    instance_path = os.path.join(app.root_path, "instance")
    os.makedirs(instance_path, exist_ok=True)

    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")

    init_db_for_app(app)

    @app.route("/")
    def home():
        history = get_history()
        return render_template("index.html", history=history)

    @app.route("/obfuscate", methods=["POST"])
    def obfuscate():
        try:
            data = request.get_json()
            url = data.get("url", "").strip()
            level = int(data.get("level", 1))
            secret_key = data.get("secret_key", "").strip() if level == 3 else None

            if not url:
                return jsonify({"error": "URL is required."}), 400

            if not is_valid_url(url):
                return jsonify({"error": "Invalid URL format."}), 400

            if level not in [1, 2, 3]:
                return jsonify({"error": "Invalid obfuscation level."}), 400

            obfuscated, generated_key = obfuscate_url(url, level=level, secret_key=secret_key)

            # Save to history
            add_history(url, obfuscated, level)

            return jsonify({
                "obfuscated": obfuscated,
                "generated_key": generated_key,
                "success": True,
            })
        except ObfuscationError as e:
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": f"Obfuscation failed: {str(e)}"}), 500

    @app.route("/deobfuscate", methods=["POST"])
    def deobfuscate():
        try:
            data = request.get_json()
            obfuscated = data.get("obfuscated", "").strip()
            level = int(data.get("level", 1))
            secret_key = data.get("secret_key", "").strip() if level == 3 else None

            if not obfuscated:
                return jsonify({"error": "Obfuscated text is required."}), 400

            if level not in [1, 2, 3]:
                return jsonify({"error": "Invalid obfuscation level."}), 400

            deobfuscated = deobfuscate_url(obfuscated, level=level, secret_key=secret_key)

            return jsonify({
                "deobfuscated": deobfuscated,
                "success": True,
            })
        except ObfuscationError as e:
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": f"Deobfuscation failed: {str(e)}"}), 500

    @app.route("/analyze", methods=["POST"])
    def analyze():
        try:
            data = request.get_json()
            url = data.get("url", "").strip()

            if not url:
                return jsonify({"error": "URL is required."}), 400

            if not is_valid_url(url):
                return jsonify({"error": "Invalid URL format."}), 400

            analysis = analyze_url(url)
            return jsonify(analysis)
        except Exception as e:
            return jsonify({"error": f"Analysis failed: {str(e)}"}), 500

    @app.route("/delete_entry/<int:entry_id>", methods=["DELETE", "POST"])
    def delete_entry(entry_id):
        try:
            delete_history(entry_id)
            return jsonify({"success": True, "message": "Entry deleted."})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Page not found."}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Internal server error."}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    port = _resolve_runtime_port()
    print(f"🚀 Starting URL Obfuscation Tool on http://localhost:{port}")
    app.run(host="127.0.0.1", port=port, debug=True, use_reloader=False)
