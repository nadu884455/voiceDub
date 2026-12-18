from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import edge_tts
import asyncio
from deep_translator import GoogleTranslator
from pydub import AudioSegment
import os
import uuid
import requests
import speech_recognition as sr

app = Flask(__name__)
CORS(app)

print("Speech Recognition ready!")
recognizer = sr.Recognizer()


@app.route('/')
def serve_index():
    return send_from_directory('/home/nanu884455/voiceDub', 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('/home/nanu884455/voiceDub', path)


@app.route('/transcribe', methods=['POST'])
def transcribe():
    if 'video' not in request.files:
        return jsonify({'error': 'No video file uploaded'}), 400
    video = request.files['video']
    temp_id = str(uuid.uuid4())
    video_path = "/tmp/" + temp_id + "_video.mp4"
    video.save(video_path)
    try:
        audio = AudioSegment.from_file(video_path)
        audio_path = "/tmp/" + temp_id + "_audio.wav"
        audio.export(audio_path, format="wav")
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
        text = recognizer.recognize_google(audio_data)
        result = {'text': text, 'language': 'en', 'segments': []}
        os.remove(video_path)
        os.remove(audio_path)
        return jsonify({'full_text': result['text'], 'language': result['language'], 'segments': result['segments']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/translate', methods=['POST'])
def translate():
    data = request.get_json()
    text = data.get('text', '')
    target_lang = data.get('target_lang', 'ur')
    try:
        translated = GoogleTranslator(source='auto', target=target_lang).translate(text)
        return jsonify({'translated_text': translated})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/tts', methods=['POST'])
async def text_to_speech():
    data = request.get_json()
    text = data.get('text', '')
    language = data.get('language', 'ur-PK')
    try:
        communicate = edge_tts.Communicate(text, language)
        output_path = "/tmp/tts_" + str(uuid.uuid4()) + ".mp3"
        await communicate.save(output_path)
        return send_file(output_path, mimetype='audio/mpeg', as_attachment=True, download_name='translated_audio.mp3')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/merge', methods=['POST'])
def merge_audio_video():
    if 'video' not in request.files or 'audio' not in request.files:
        return jsonify({'error': 'Both video and audio files required'}), 400
    video = request.files['video']
    audio = request.files['audio']
    temp_id = str(uuid.uuid4())
    video_path = "/tmp/" + temp_id + "_video.mp4"
    audio_path = "/tmp/" + temp_id + "_audio.mp3"
    output_path = "/tmp/" + temp_id + "_output.mp4"
    video.save(video_path)
    audio.save(audio_path)
    try:
        cmd = "ffmpeg -i '" + video_path + "' -i '" + audio_path + "' -c:v copy -map 0:v:0 -map 1:a:0 -y '" + output_path + "'"
        os.system(cmd)
        os.remove(video_path)
        os.remove(audio_path)
        return send_file(output_path, mimetype='video/mp4', as_attachment=True, download_name='dubbed_video.mp4')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/search-movies', methods=['GET'])
def search_movies():
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Please provide a search query'}), 400
    results = []
    streaming_links = []
    try:
        ia_url = "https://archive.org/advancedsearch.php?q=" + query.replace(" ", "+") + "+AND+mediatype:movies&fl[]=identifier&fl[]=title&fl[]=year&rows=10&output=json"
        resp = requests.get(ia_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            docs = data.get('response', {}).get('docs', [])
            for doc in docs[:8]:
                identifier = doc.get('identifier', '')
                results.append({
                    'title': doc.get('title', 'Unknown'),
                    'year': doc.get('year', 'N/A'),
                    'source': 'Internet Archive',
                    'download_url': "https://archive.org/details/" + identifier,
                    'type': 'Public Domain (Free)',
                    'safe': True
                })
    except:
        pass
    streaming_links = [
        {'name': 'Internet Archive', 'url': 'https://archive.org/search?query=' + query.replace(" ", "+"), 'description': 'Free classic & public domain movies - 100% legal', 'icon': '🏛️'},
        {'name': 'YouTube Free Movies', 'url': 'https://www.youtube.com/results?search_query=' + query.replace(" ", "+") + '+full+movie', 'description': 'Free full movies on YouTube', 'icon': '▶️'},
        {'name': 'Tubi TV', 'url': 'https://tubitv.com/search/' + query.replace(" ", "+"), 'description': 'Free streaming with ads (legal)', 'icon': '📺'},
        {'name': 'Pluto TV', 'url': 'https://pluto.tv/search?q=' + query.replace(" ", "+"), 'description': 'Free live TV channels (legal)', 'icon': '📡'},
        {'name': 'Crackle', 'url': 'https://www.crackle.com/search?q=' + query.replace(" ", "+"), 'description': 'Free movies & shows (Sony)', 'icon': '🎬'},
        {'name': 'Plex Free', 'url': 'https://watch.plex.tv/search?q=' + query.replace(" ", "+"), 'description': 'Free movies & TV shows', 'icon': '🎥'},
        {'name': 'Hulu Free', 'url': 'https://www.hulu.com/search?q=' + query.replace(" ", "+"), 'description': 'Streaming service (free tier)', 'icon': '📱'},
    ]
    return jsonify({'query': query, 'results': results, 'streaming_links': streaming_links})


@app.route('/search-dramas', methods=['GET'])
def search_dramas():
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Please provide a search query'}), 400
    results = []
    
    try:
        ia_url = "https://archive.org/advancedsearch.php?q=" + query.replace(" ", "+") + "+AND+mediatype:movies+AND+(drama+OR+series)&fl[]=identifier&fl[]=title&fl[]=year&rows=10&output=json"
        resp = requests.get(ia_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            docs = data.get('response', {}).get('docs', [])
            for doc in docs[:8]:
                identifier = doc.get('identifier', '')
                results.append({
                    'title': doc.get('title', 'Unknown'),
                    'year': doc.get('year', 'N/A'),
                    'source': 'Internet Archive',
                    'download_url': "https://archive.org/details/" + identifier,
                    'type': 'Public Domain (Free)',
                    'safe': True
                })
    except:
        pass
    
    asian_dramas_links = [
        {'name': 'Viki (Rakuten)', 'url': 'https://www.viki.com/search?q=' + query.replace(" ", "+"), 'description': 'Korean, Chinese, Japanese dramas - free with subtitles', 'icon': '🌏', 'region': 'Asian'},
        {'name': 'WeTV', 'url': 'https://wettv.com/search?keyword=' + query.replace(" ", "+"), 'description': 'Chinese dramas free streaming', 'icon': '🐉', 'region': 'Chinese'},
        {'name': 'iQiyi', 'url': 'https://www.iq.com/search?key=' + query.replace(" ", "+"), 'description': 'Chinese dramas (free tier available)', 'icon': '🎭', 'region': 'Chinese'},
        {'name': 'KOCOWA', 'url': 'https://www.kocowa.com/en_US/search?q=' + query.replace(" ", "+"), 'description': 'Korean dramas official platform', 'icon': '🇰🇷', 'region': 'Korean'},
        {'name': 'Rakuten VIKI', 'url': 'https://www.viki.com/', 'description': 'Largest Asian drama library', 'icon': '⭐', 'region': 'Asian'},
        {'name': 'YouTube Asian Dramas', 'url': 'https://www.youtube.com/results?search_query=' + query.replace(" ", "+") + '+korean+drama+chinese+drama+japanese+drama', 'description': 'Free Asian dramas on YouTube', 'icon': '▶️', 'region': 'Asian'},
        {'name': 'DramaFever', 'url': 'https://www.dramafever.com/search/?q=' + query.replace(" ", "+"), 'description': 'Classic Asian drama collection', 'icon': '📺', 'region': 'Asian'},
        {'name': 'MyDramaList', 'url': 'https://mydramalist.com/search?q=' + query.replace(" ", "+"), 'description': 'Drama database with watchlist links', 'icon': '📋', 'region': 'Asian'},
        {'name': 'Netflix Asian', 'url': 'https://www.netflix.com/search?q=' + query.replace(" ", "+"), 'description': 'Premium Asian dramas (free trial)', 'icon': '🎬', 'region': 'Asian'},
        {'name': 'Prime Video Asian', 'url': 'https://www.primevideo.com/search/ref=ap_tv_2_1_x?phrase=' + query.replace(" ", "+"), 'description': 'Some Asian dramas free with Prime', 'icon': '📦', 'region': 'Asian'},
    ]
    
    streaming_links = [
        {'name': 'YouTube Dramas', 'url': 'https://www.youtube.com/results?search_query=' + query.replace(" ", "+") + '+drama+episode', 'description': 'Free drama episodes on YouTube', 'icon': '▶️'},
        {'name': 'Tubi TV Dramas', 'url': 'https://tubitv.com/search/' + query.replace(" ", "+"), 'description': 'Free drama streaming (legal)', 'icon': '📺'},
    ] + asian_dramas_links
    
    return jsonify({'query': query, 'results': results, 'streaming_links': streaming_links})


@app.route('/search-livestream', methods=['GET'])
def search_livestream():
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Please provide a search query'}), 400
    livestream_links = [
        {'name': 'YouTube Live', 'url': 'https://www.youtube.com/results?search_query=' + query.replace(" ", "+") + '+live', 'description': 'Watch live streams on YouTube', 'icon': '🔴'},
        {'name': 'Twitch', 'url': 'https://www.twitch.tv/search?term=' + query.replace(" ", "+"), 'description': 'Live streaming platform', 'icon': '💜'},
        {'name': 'Pluto TV Live', 'url': 'https://pluto.tv/search?q=' + query.replace(" ", "+"), 'description': 'Free live TV channels', 'icon': '📡'},
        {'name': 'Tubi Live', 'url': 'https://tubitv.com/live', 'description': 'Free live TV (legal)', 'icon': '📺'},
        {'name': 'Plex Live TV', 'url': 'https://watch.plex.tv/en-IN/live-tv', 'description': 'Free live TV channels', 'icon': '🎥'},
        {'name': 'Samsung TV Plus', 'url': 'https://www.samsungtvplus.com/', 'description': 'Free live TV channels', 'icon': '📱'},
    ]
    return jsonify({'query': query, 'livestream_links': livestream_links})


if __name__ == '__main__':
    print("=" * 50)
    print("VoiceDub Server Starting...")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False)
