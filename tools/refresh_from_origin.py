# Re-downloads the pages whose content changes every month (home, lists, products, benefit pages) from the original
# site into the mirror, plus any new images they use. Reviews and boards are left as they are.
#   python tools/refresh_from_origin.py full   then   python tools/fetch_ajax.py full   then   python tools/finalize.py full out
import os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, unquote

ROOT = sys.argv[1]
ORIGIN = 'https://www.cuckoo-rentalmall.co.kr'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
FIXED = ['/user', '/user/best_product', '/user/sale_product', '/user/sub3011', '/user/sub4015', '/user/sub4020',
         '/user/sub5011', '/user/sub5014', '/user/sub5015', '/user/sub6010', '/user/sub6011']
LINK = re.compile(r"""["'](/user/(?:product_detail\?product_no=[0-9-]+(?:&(?:amp;)?category_no=\d+)?|product_list/run/category_no/\d+))["'#]""")
ASSET = re.compile(r"""["'(](/(?:ext|site_data|modules|images|common)/[^"'()\s<>\\?]+\.[A-Za-z0-9]{2,5})(?=["'?)])""")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(quote(url, safe=':/?&=%'), headers=UA), timeout=60).read()


def disk(path):
    """Site path -> file in the mirror ('?' is stored as a fullwidth '？' on Windows)."""
    name = 'user.html' if path == '/user' else path.lstrip('/') + '.html'
    return os.path.join(ROOT, *(name.replace('?', '？') if os.name == 'nt' else name).split('/'))


def page(path):
    try:
        body = get(ORIGIN + path)
    except Exception as e:
        return path, None, str(e)
    text = body.decode('utf-8', 'replace')
    if 'id="diFooter"' not in text or '제품정보가 존재하지 않습니다' in text:
        return path, None, 'not a full page'
    return path, body, text


# every product and list page already in the mirror, so ones the menus no longer link are refreshed too
KNOWN = []
for d, _, fs in os.walk(os.path.join(ROOT, 'user')):
    for f in fs:
        rel = os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/').replace('？', '?')
        if f.endswith('.html') and re.match(r'user/(product_detail\?product_no=|product_list(\?|/run/category_no/\d+\.html$))', rel):
            KNOWN.append('/' + rel[:-5])
seen, todo, failed, saved = set(), FIXED + KNOWN, [], 0
texts = []
while todo:
    batch = [p for p in dict.fromkeys(todo) if p not in seen]
    todo = []
    seen.update(batch)
    with ThreadPoolExecutor(6) as ex:
        for path, body, text in ex.map(page, batch):
            if body is None:
                failed.append((path, text))
                continue
            f = disk(path)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'wb').write(body)
            saved += 1
            texts.append(text)
            todo += [m.replace('&amp;', '&') for m in LINK.findall(text)]
open(os.path.join(ROOT, 'index.html'), 'wb').write(open(disk('/user'), 'rb').read())

# commented-out markup still names files we must not publish (the template's SK매직 seller marks)
assets = {a for t in texts for a in ASSET.findall(re.sub(r'<!--.*?-->', '', t, flags=re.S))}
missing = sorted(a for a in assets if not os.path.isfile(os.path.join(ROOT, *unquote(a).lstrip('/').split('/'))))


def asset(a):
    try:
        body = get(ORIGIN + a)
    except Exception as e:
        return a, str(e)
    f = os.path.join(ROOT, *unquote(a).lstrip('/').split('/'))
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(body)
    except OSError as e:
        return a, str(e)
    return a, None


with ThreadPoolExecutor(6) as ex:
    bad = [(a, e) for a, e in ex.map(asset, missing) if e]
# product photos live on the original seller's image host; the build serves them from /daon
DAON = re.compile(r"https?://(?:www\.)?daonhomesys\.com/([^\"'\s)<>\\?]+)")
photos = sorted({p for t in texts for p in DAON.findall(t.replace('\\/', '/'))
                 if not p.lower().endswith(('.mp4', '.webm', '.mov'))
                 and not os.path.isfile(os.path.join(ROOT, 'daon', *unquote(p).split('/')))
                 and not os.path.isfile(os.path.join(ROOT, 'ext', p.rsplit('/', 1)[-1]))})


def photo(p):
    try:
        body = get('https://www.daonhomesys.com/' + quote(unquote(p)))
        f = os.path.join(ROOT, 'daon', *unquote(p).split('/'))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(body)
    except Exception as e:
        return p, str(e)
    return p, None


with ThreadPoolExecutor(6) as ex:
    gone = [(p, e) for p, e in ex.map(photo, photos) if e]
print('new photos', len(photos) - len(gone), '| photos gone upstream', len(gone))
print('pages saved', saved, '| failed', len(failed), '| new assets', len(missing) - len(bad), '| assets failed', len(bad))
for p, e in failed:
    print('  PAGE', p, e)
for a, e in bad:
    print('  ASSET', a, e)
