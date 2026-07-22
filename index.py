from flask import Flask
from yt_stream import *

app = Flask(__name__)

@app.route("/download/<youtube_link>")
def download(youtube_link):
    movie_link = "https://www.youtube.com/watch?v=" + youtube_link
    info = get_stream_links(movie_link)
    
    print("format_id:", info.format_id)
    print("vcodec:", info.vcodec)
    print("acodec:", info.acodec)
    print("url:", info.url)

    return f'<video controls src="{info.url}"></video>'
if __name__ == "__main__":
    app.run()