import tempfile
import subprocess
import logging
from flask import Flask, request, send_file, jsonify

logging.basicConfig(level=logging.DEBUG)
app = Flask(__name__)
app.logger.setLevel(logging.DEBUG)

@app.post('/api/tts')
def tts():
    data = request.get_json(force=True)
    app.logger.debug(f"Request data: {data}")
    text = (data or {}).get('text') or ''
    app.logger.debug(f"Text to synthesize: {text}")
    if not text.strip():
        return jsonify({'error': 'no text'}), 400
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        wav_path = f.name
    # Use espeak-ng to synthesize quickly to wav
    try:
        cmd = ['espeak-ng', '-s', '165', '-v', 'en-us', '-w', wav_path, text]
        app.logger.debug(f"Running TTS command: {cmd}")
        subprocess.check_call(cmd)
    except Exception as e:
        app.logger.error(f"TTS synthesis failed: {e}")
        return jsonify({'error': str(e)}), 500
    app.logger.debug(f"Synthesized wav at: {wav_path}")
    return send_file(wav_path, mimetype='audio/wav')

@app.get('/health')
def health():
    return {'ok': True}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5005)

