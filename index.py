from flask import Flask , render_template
from yt_stream import *
import os

app = Flask(__name__)
@app.route("/")
def index():
    return render_template("index.html")
@app.route("/download/<youtube_link>")
def download(youtube_link):
    movie_link = "https://www.youtube.com/watch?v=" + youtube_link
    info = get_stream_links(movie_link)
    
    print("format_id:", info.format_id)
    print("vcodec:", info.vcodec)
    print("acodec:", info.acodec)
    print("url:", info.url)

    return f'<video controls src="{info.url}"></video>\n<a href="{info.url}" download>Download</a>'
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)