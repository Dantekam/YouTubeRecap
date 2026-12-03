import json, re, os, time, argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import Counter, defaultdict
from urllib.parse import urlparse, parse_qs
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import requests, isodate

ROOT = Path(__file__).resolve().parent

def parse_history():
    raw = (ROOT/'watch-history.html').read_text(encoding='utf-8')
    events=[]; skipped=Counter()
    for chunk in raw.split('<div class="outer-cell ')[1:]:
        if 'From Google Ads' in chunk:
            skipped['ads']+=1; continue
        soup=BeautifulSoup(chunk, 'html.parser')
        cell=soup.select_one('.content-cell')
        if not cell or not cell.get_text().startswith('Watched'):
            skipped['other']+=1; continue
        a=cell.find('a'); url=a.get('href','') if a else ''
        u=urlparse(url); vid=parse_qs(u.query).get('v',[''])[0]
        if not vid and u.path.startswith('/shorts/'): vid=u.path.split('/')[2]
        if not re.fullmatch(r'[\w-]{11}',vid):
            skipped['missing_id']+=1; continue
        stamp=re.search(r'([A-Za-z]{3} \d{1,2}, \d{4}, \d{1,2}:\d{2}:\d{2}\s*[AP]M)\s+([A-Z]{2,5})',cell.get_text(' ',strip=True))
        try:
            zone={'EST':-5,'EDT':-4,'CST':-6,'CDT':-5,'MST':-7,'MDT':-6,'PST':-8,'PDT':-7,'UTC':0,'GMT':0}[stamp[2]]
            dt=datetime.strptime(' '.join(stamp[1].split()),'%b %d, %Y, %I:%M:%S %p').replace(tzinfo=timezone(timedelta(hours=zone)))
        except (ValueError,TypeError,KeyError):
            skipped['unparsed_timestamp']+=1; continue
        links=cell.find_all('a')
        events.append((dt,vid,a.get_text(),links[1].get_text() if len(links)>1 else 'Unknown'))
    print('Included:',len(events),'Excluded:',dict(skipped))
    return sorted(events),dict(skipped)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--completion', type=float, default=0.5, help='Assumed completion fraction for session-ending videos')
    args = parser.parse_args()
    if not 0 <= args.completion <= 1: parser.error('completion must be between 0 and 1')
    load_dotenv(ROOT/'.env'); key=os.getenv('YOUTUBE_API_KEY')
    events,skipped=parse_history()
    path = ROOT / 'video_cache.json'
    cache = {}
    for cache_file in (path, path.with_suffix('.tmp')):
        if cache_file.exists():
            try:
                recovered = json.loads(
                    cache_file.read_text(encoding='utf-8')
                )
                cache.update(recovered)
                print(f"Recovered {len(recovered):,} IDs from {cache_file.name}")
            except (json.JSONDecodeError, OSError):
                print(f"Could not read {cache_file.name}. Skipping.")

    print(f"Total cached video IDs: {len(cache):,}")
    ids=sorted({e[1] for e in events}-cache.keys())
    print(f'{len(ids):,} uncached IDs; {(len(ids)+49)//50:,} API requests needed.')
    if ids and not key: raise SystemExit("Set YOUTUBE_API_KEY in .env first.")
    for i in range(0,len(ids),50):
        batch=ids[i:i+50]
        try:
            r=requests.get('https://www.googleapis.com/youtube/v3/videos',params={'part':'contentDetails,snippet','id':','.join(batch),'key':key},timeout=30)
        except requests.RequestException:
            raise SystemExit('Network error. Run again to resume.') from None
        if not r.ok: raise SystemExit(f'API error HTTP {r.status_code}. Check key, API enablement and quota; rerun to resume.')
        found={}
        for item in r.json().get('items',[]):
            found[item['id']]={'seconds':isodate.parse_duration(item['contentDetails']['duration']).total_seconds(),'channel':item['snippet']['channelTitle'],'category':item['snippet']['categoryId']}
        cache.update({v:found.get(v) for v in batch})
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(cache), encoding='utf-8')
        for attempt in range(30):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 29:
                    raise
                print("Cache file temporarily locked. Retrying...")
                time.sleep(1)
        if i%500==0 or i+50>=len(ids): print(f'Lookups: {min(i+50,len(ids)):,}/{len(ids):,}')
    output = analyze(events, cache, args.completion)
    (ROOT/'analytics.json').write_text(json.dumps({'excluded':skipped, **output},indent=2),encoding='utf-8')
    for year, y in output['years'].items():
        print(year, 'views:', y['views'], 'estimated minutes:', y['estimated_minutes'])
    print('Saved analytics.json. Estimates are not actual playback measurements.')

CATEGORIES = {'1':'Film & Animation','2':'Autos & Vehicles','10':'Music','15':'Pets & Animals','17':'Sports','19':'Travel & Events','20':'Gaming','22':'People & Blogs','23':'Comedy','24':'Entertainment','25':'News & Politics','26':'Howto & Style','27':'Education','28':'Science & Technology','29':'Nonprofits & Activism'}

def analyze(events, cache, completion=0.5):
    def bucket():
        return dict(views=0, matched=0, full=0, proxy=0, proxy_views=0, estimate=0, outliers=0, unique=set(), channels=Counter(), channel_time=Counter(), categories=Counter(), videos=Counter(), titles={}, months=Counter(), hours=Counter(), sessions=defaultdict(float))
    years=defaultdict(bucket)
    total=bucket()
    session=0
    for i,(dt,vid,title,channel) in enumerate(events):
        if i and (dt-events[i-1][0]).total_seconds()>1800: session+=1
        gap=(events[i+1][0]-dt).total_seconds() if i+1<len(events) else None
        meta=cache.get(vid) or {}
        duration=meta.get('seconds',0) or 0
        channel=meta.get('channel') or channel or 'Unknown'
        category=CATEGORIES.get(str(meta.get('category')), 'Unknown / Other')
        short=gap is not None and 0<gap<=1800
        proxy=min(duration,gap) if duration>0 and short else 0
        # Cap the assumed session-ending contribution at 60 minutes.
        estimate=proxy if short else min(duration*completion,3600) if duration>0 else 0
        if gap is not None: estimate=min(estimate,max(0,gap))
        for b in (years[dt.year],total):
            b['views']+=1; b['unique'].add(vid); b['videos'][vid]+=1; b['titles'][vid]=title
            b['channels'][channel]+=1; b['categories'][category]+=1
            b['months'][dt.strftime('%Y-%m')]+=1; b['hours'][dt.hour]+=1
            b['sessions'][session]+=estimate
            if duration<=0: continue
            b['matched']+=1; b['full']+=duration; b['proxy']+=proxy; b['proxy_views']+=int(short)
            b['estimate']+=estimate; b['channel_time'][channel]+=estimate
            b['outliers']+=int(duration>86400)
    def summarize(b):
        minutes=lambda seconds: round(seconds/60,2)
        return dict(views=b['views'],unique_videos=len(b['unique']),matched_views=b['matched'],full_content_minutes=minutes(b['full']),short_gap_proxy_minutes=minutes(b['proxy']),proxy_covered_views=b['proxy_views'],estimated_minutes=minutes(b['estimate']),duration_outlier_views=b['outliers'],top_channels=b['channels'].most_common(20),top_channels_by_estimated_minutes=[(c,minutes(t)) for c,t in b['channel_time'].most_common(20)],categories=b['categories'].most_common(),monthly_views=dict(sorted(b['months'].items())),hourly_views={str(h):b['hours'][h] for h in range(24)},most_rewatched=[dict(title=b['titles'][v],video_id=v,url='https://www.youtube.com/watch?v='+v,views=n) for v,n in b['videos'].most_common(20) if n>1],session_count=len(b['sessions']),longest_estimated_session_minutes=minutes(max(b['sessions'].values(),default=0)))
    return {'methodology':{'session_gap_minutes':30,'session_end_completion_fraction':completion,'session_end_cap_minutes':60,'outlier_threshold_hours':24,'missing_duration_policy':'Excluded from time estimates, included in counts','warning':'Estimates assume sequential playback and may overestimate or underestimate actual viewing.'},'years':{str(y):summarize(b) for y,b in sorted(years.items())},'all_time':summarize(total)}

if __name__=='__main__': main()
