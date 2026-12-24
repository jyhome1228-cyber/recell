import concurrent.futures, json, pathlib, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
root = pathlib.Path(__file__).resolve().parents[1]
base = 'https://recelleclore.co.kr/'
key = 'f374bb5f1ec1f7a65cd2eab59585e41c'
headers = {'User-Agent':'RECELL-SEO-Verification/1.0','Cache-Control':'no-cache'}
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=15) as r:
        if r.status != 200 or urllib.parse.urlsplit(r.geturl()).netloc != 'recelleclore.co.kr':
            raise ValueError(url)
        return r.read().replace(b'\r\n',b'\n')
def verify(pair):
    url, path = pair
    if fetch(url) != (root/path).read_bytes().replace(b'\r\n',b'\n'):
        raise ValueError('Live content mismatch: '+url)
urls = [e.text for e in ET.parse(root/'sitemap.xml').findall('{*}url/{*}loc')]
assert len(urls) == len(set(urls)) and all(u.startswith(base) for u in urls)
pairs = [(u, u[len(base):]+'index.html') for u in urls] + [(base+p,p) for p in ['sitemap.xml','robots.txt','llms.txt',key+'.txt']]
for attempt in range(12):
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: list(pool.map(verify,pairs))
        break
    except Exception as e:
        print(f'Waiting for deployment {attempt+1}/12: {e}', flush=True)
        if attempt == 11: raise
        time.sleep(20)
print(f'Public verification passed: {len(urls)} HTML pages plus sitemap, robots, llms and key',flush=True)
payload=json.dumps({'host':'recelleclore.co.kr','key':key,'keyLocation':base+key+'.txt','urlList':urls}).encode()
req=urllib.request.Request('https://api.indexnow.org/indexnow',data=payload,headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
with urllib.request.urlopen(req, timeout=30) as r:
    if r.status not in (200,202): raise ValueError(r.status)
    print(f'IndexNow HTTP {r.status}: {len(urls)} URLs submitted; acceptance is not indexing.')
