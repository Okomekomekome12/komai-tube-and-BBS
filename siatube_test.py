import requests

def get_stream_url(video_id):
    res = requests.get(f"https://siatube.com/api/stream/{video_id}")
    print(res.status_code)
    if res.status_code != 200:
        return None
    print(res.text)
    data = res.json()
    muxed = data.get("streams", {}).get("muxed", [])
    if not muxed:
        return None
    return muxed[0].get("streamUrl")

link = get_stream_url("IQpGoQ7oDLY")
print(link)