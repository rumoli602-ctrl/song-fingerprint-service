import os
import subprocess
import tempfile

from flask import Flask, request, jsonify

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({
        "status": "ok"
    })


@app.post("/fingerprint")
def fingerprint():
    if "file" not in request.files:
        return jsonify({
            "error": "Audio file is required"
        }), 400

    audio_file = request.files["file"]

    if not audio_file.filename:
        return jsonify({
            "error": "Invalid filename"
        }), 400

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=os.path.splitext(audio_file.filename)[1],
        ) as temp_file:
            audio_file.save(temp_file.name)
            temp_path = temp_file.name

        result = subprocess.run(
            [
                "fpcalc",
                "-json",
                temp_path,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode != 0:
            return jsonify({
                "error": "Fingerprint generation failed",
                "details": result.stderr,
            }), 500

        import json

        data = json.loads(result.stdout)

        return jsonify({
            "duration": data.get("duration"),
            "fingerprint": data.get("fingerprint"),
        })

    except subprocess.TimeoutExpired:
        return jsonify({
            "error": "Fingerprint generation timed out"
        }), 504

    except Exception as error:
        return jsonify({
            "error": "Unexpected server error",
            "details": str(error),
        }), 500

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))

    app.run(
        host="0.0.0.0",
        port=port,
    )