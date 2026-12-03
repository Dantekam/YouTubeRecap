"""Refresh creator artwork for the existing analytics dashboard."""
import json, os
from pathlib import Path
from collections import defaultdict
import requests
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parent

def main():
    load_dotenv(ROOT / '.env')
    key = os.getenv('YOUTUBE_API_KEY')
    if not key: raise SystemExit('Set YOUTUBE_API_KEY in .env first.')
    data = json.loads((ROOT/'analytics.json').read_text(encoding='utf-8'))
    cache = json.loads((ROOT/'video_cache.json').read_text(encoding='utf-8'))
    names = {n for d in [*data['years'].values(), data.get('all_time', {})] for field in ('top_channels','top_channels_by_estimated_minutes') for n,_ in d.get(field,[]) if n != 'Unknown'}
    candidates = defaultdict(list)
    for vid, meta in cache.items():
        if meta and meta.get('channel') in names: candidates[meta['channel']].append(vid)
    def fetch(resource, ids):
        for i in range(0,len(ids),50):
            try:
                r=requests.get('https://www.googleapis.com/youtube/v3/'+resource,params={'part':'snippet','id':','.join(ids[i:i+50]),'key':key},timeout=30)
            except requests.RequestException: raise SystemExit('Network error; retry later.') from None
            if not r.ok: raise SystemExit(f'YouTube API error HTTP {r.status_code}; retry later.')
            yield from r.json().get('items',[])
    # Inspect all available videos for ranked creators to detect ambiguous names.
    ids = [v for vs in candidates.values() for v in vs]
    matches = defaultdict(set)
    for item in fetch('videos',ids):
        old=cache[item['id']]['channel']; snippet=item['snippet']
        matches[old].add(snippet['channelId'])
    channels = {next(iter(v)) for v in matches.values() if len(v)==1}
    profiles={}
    for item in fetch('channels',sorted(channels)):
        s=item['snippet']; thumbs=s.get('thumbnails',{})
        url=next((thumbs[k]['url'] for k in ('high','medium','default') if k in thumbs),'')
        if url.startswith('https://'): profiles[item['id']]={'url':url,'id':item['id'],'title':s['title']}
    artwork={n:profiles[next(iter(v))] for n,v in matches.items() if len(v)==1 and next(iter(v)) in profiles}
    data['creator_artwork']=artwork
    (ROOT/'analytics.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(f'Refreshed {len(artwork)} of {len(names)} ranked creator profiles. Missing or ambiguous channels use initials.')
if __name__=='__main__': main()
