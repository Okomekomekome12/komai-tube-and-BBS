from flask import Flask , render_template
import os
import requests
import time
app = Flask(__name__)
def get_stream_url(video_id):
    res = requests.get(f"https://siatube.com/api/stream/{video_id}")
    print(res.status_code)
    if res.status_code != 200:
        return "error"
    print(res.text)
    data = res.json()
    muxed = data.get("streams", {}).get("muxed", [])
    if not muxed:
        return "no muxed"
    return muxed[0].get("streamUrl")
@app.route("/")
def index():
    return render_template("index.html")
@app.route("/download/<youtube_link>")
def download(youtube_link):
    info = get_stream_url(youtube_link)

    print("url:", info)
    if info == "error":
        return "<p>取得に失敗したお（\n3秒くらい経ってもう一度やり直して</p>"
    if info == "no muxed":
        return "<p>再生できる動画がないお（\n諦　め　て　下　さ　い（（（"
    return f'<video controls src="{info}"></video>\n<a href="{info}" download>Download</a>'
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)