# Second round of Cuckoo certification review fixes, applied on top of the built site.
#   python tools/review_fixes.py out      (also called at the end of finalize.py)
# Safe to run again: every rule only matches the unfixed markup.
import os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = '/user/product_list/run/category_no/'

# (which files, pattern, replacement)
RULES = [
    # sub-category tabs pointed at 'N/index.html#pro': the jump to #pro happened before the banners above collapsed,
    # leaving the visitor far below the product list. The plain N.html pages open at the top.
    (r'category_no/', re.compile(r'''href=(["'])(?:\.\./)?(\d+)/index\.html#pro\1'''), r'href=\1' + CAT + r'\2.html\1'),
    # 렌탈후기: searching needs the server (it landed on the 준비 중 page), and six category tabs have no reviews
    (r'user/review', re.compile(r"<div id='list_search'>.*?</div>", re.S), ''),
    (r'user/review', re.compile(r'<li[^>]*><a href="(?:/user/)?review%3Fcate_no=(?:14|15|20|23|26|30)\.html"[^>]*>[^<]*</a></li>\s*'), ''),
    # menu: the 온라인 무료상담 page exists again (tools/sub3010.html)
    (r'', re.compile(r'''href=(["'])javascript:f_free_request\(\);\1(?=>(?:온라인 무료상담|무료상담)</a>)'''), r'href=\1/user/sub3010.html\1'),
    # 제휴카드: a competitor's card table was left in a comment; the box that held a removed phone number is empty
    (r'', re.compile(r'<!-- <img src="/modules/user/img/skin01/sub/card_02\.gif" alt=""> -->'), ''),
    (r'', re.compile(r'<span style="background:#fff;border:1px solid #ccc;border-radius:5px;padding:10px;font-size:15px;"></span>\s*'), ''),
    # 사은품: two gifts carried a competitor's brand name
    (r'user/sub5011', re.compile(r"<ul>\s*<li class='gt_pro_nm'>SK매직<br>(?:(?!</ul>).)*</ul>\s*", re.S), ''),
    # product spec styles copied from a competitor's site: a broken icon URL pointing at their server
    (r'product_detail', re.compile(r"url\('[^']*static\.skmagic\.com[^']*'\)"), 'none'),
    # our number is longer than the one the box was sized for and wrapped onto two lines
    (r'', re.compile(r'<p class="dcCusNumber">(?=070-8652-7471</p>)'), '<p class="dcCusNumber" style="font-size:33px;white-space:nowrap;letter-spacing:-1px">'),
    # Links go where the original site sends them: the first round repointed several banners by its own judgement,
    # and the owner wants every banner to behave as on the original.
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1694051088_Mz6lxsE4_1main\.jpg")'), 'href="/user/product_list/run/category_no/35.html"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1586144459_fBxO0UnJ_topbanner0\.jpg")'), 'href="/user/product_list/run/category_no/10.html"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1586224098_OKiyfTdS_eventbanne\.jpg")'), 'href="/user/sub5011.html"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1659081972_L6KNSslv_topbanner1\.jpg")'), 'href="/"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*(?:1586232128_I0ET6j3i_03\.png|1586232128_TkcRGBHg_05\.jpg|1622161551_5t04UrKS_topbanner0\.jpg|1662531938_zywxneoi_main03\.jpg)")'), 'href="/user/sub3010.html"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1694152758_CE1QylzL_5main\.jpg")'), 'href="/user/product_list/run/category_no/14.html"'),
    (r'', re.compile(r'href="[^"]*"(?=[^>]*>\s*<img src="[^"]*1586141009_ltb4qhWM_bottombann\.jpg")'), 'href="/user/product_list/run/category_no/10.html"'),
    (r'', re.compile(r'href="javascript:f_free_request\(\);"(?= class="dcBtnMore">더보기)'), 'href="/user/sub3010.html"'),
    (r'', re.compile(r'href="/user/sub3011\.html"(?=[^>]*>\s*무료상담 신청현황)'), 'href="/user/sub3010.html"'),
    # board attachments are saved without an extension; name the download as the link text does
    (r'user/board/view', re.compile(r'<a href="([^"]*download/board_cd/[^"]*)">([^<:]+?) : '), r'<a href="\1" download="\2">\2 : '),
    # main page tabs called sliders that may not exist yet
    (r'', re.compile(r'(?<!try \{ )(slider_20190400(?:09|10))\.reloadSlider\(\);'), r'try { \1.reloadSlider(); } catch (e) {}'),
]

# files that must not be published
REMOVE = [
    'ext/1617676870_JvjRYDZs_ECBFA0ECBF.png',                 # KB 국민카드 card image (HQ-only)
    'modules/user/img/skin01/sub/card_02.gif',                # competitor card table incl. KB
    'site_data/banner_mst/1662531938_SdNIYOpc_main05.jpg',    # Falomo banner (partnership ended)
    'site_data/banner_mst/1586141009_mzYu9D0R_bottombann.jpg',  # members-only FAQ banner, no longer shown
    'user/sub6012.html',                                      # "페이지 준비중입니다"
    'user/sub6020.html',                                      # unlinked event page with competitor-branded photos
    'modules/user/img/skin01/sub/sub6020-event-banner1.jpg',
    'modules/user/img/skin01/sub/sub6020-event-banner2.jpg',
    'user/product_detail?product_no=202012-0053.html',        # "제품정보가 존재하지 않습니다" stub, never linked
] + ['user/review?cate_no=%s.html' % c for c in (14, 15, 20, 23, 26, 30)]  # review tabs with no reviews

INJECTED = re.compile(r'<script src="/common/js/consult\.js"></script><script src="/common/js/catalog\.js"></script>\n(?=</body>)')
STUB = re.compile(r'<script>window\.kakaoPixel=.*?window\.gtag=function\(\)\{\};</script>')


def real(root, rel):
    """Path on disk; on Windows a '?' in a name is stored as a fullwidth '？'."""
    p = os.path.join(root, *rel.split('/'))
    return p if os.path.exists(p) or os.name != 'nt' else p.replace('?', '？')


def real_new(root, rel):
    """Path to write a file at; '?' becomes '？' on Windows."""
    return os.path.join(root, *(rel.replace('?', '？') if os.name == 'nt' else rel).split('/'))


def read(p):
    return open(p, encoding='utf-8', errors='surrogateescape').read()


def write(p, s):
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)


def apply(root):
    changed = removed = 0
    for rel in REMOVE:
        p = real(root, rel)
        if os.path.isfile(p):
            os.remove(p); removed += 1
    cat = os.path.join(root, 'user', 'product_list', 'run', 'category_no')
    for d in os.listdir(cat):  # the 'N/index.html' copies are only reachable through the #pro tab links removed above
        if os.path.isdir(os.path.join(cat, d)) and d.isdigit():
            shutil.rmtree(os.path.join(cat, d)); removed += 1
    for f in ('consult.js', 'catalog.js', 'mock.js', 'sort_order.json'):
        shutil.copyfile(os.path.join(HERE, f), os.path.join(root, 'common', 'js', f))
    shutil.copyfile(os.path.join(HERE, 'sub3010.html'), os.path.join(root, 'user', 'sub3010.html'))
    # Pages synced from the original after the mirror was taken (three new products, two changed prices): the finished
    # pages are kept in tools/pages, with '？' for '?' in their names, and replace whatever the mirror produced.
    pages = os.path.join(HERE, 'pages')
    for d, _, fs in os.walk(pages):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), pages).replace(os.sep, '/').replace('？', '?')
            shutil.copyfile(os.path.join(d, f), real_new(root, rel))
    # Vercel serves this folder: the original site's address forms (no .html, ?query, /muser) map onto the saved files
    shutil.copyfile(os.path.join(HERE, 'vercel.json'), os.path.join(root, 'vercel.json'))
    # the board's image zoom opened a server page; this static one shows the image instead
    shutil.copyfile(os.path.join(HERE, 'img_view.html'), os.path.join(root, 'user', 'board', 'img_view.html'))
    # review lists: '+ 더보기' and the photo open a saved popup page; most reviews have none saved and showed the 준비 중 page
    pd = os.path.join(root, 'user', 'product_detail')
    have = set(re.findall(r'review_no=([0-9-]+)', ' '.join(os.listdir(pd))))
    more = re.compile(r'''(?:<br\\?/><br\\?/>)?<span onClick=\\?"f_rev_detail\('([0-9-]+)'\)\\?"[^>]*>\+ 더보기<\\?/span>| onClick=\\?"f_rev_detail\('([0-9-]+)'\)\\?"''')
    revs = os.path.join(root, 'mock', 'ajax_rev_list_html')
    for f in os.listdir(revs):
        s = read(os.path.join(revs, f))
        t = more.sub(lambda m: m[0] if (m[1] or m[2]) in have else '', s)
        if t != s:
            write(os.path.join(revs, f), t); changed += 1
    # description images hosted on other servers that no longer load (tools/broken_images.txt): a missing picture is
    # better than a broken-image box
    gone = [u.strip() for u in open(os.path.join(HERE, 'broken_images.txt'), encoding='utf-8') if u.strip()]
    dead_img = re.compile(r'''<img[^>]*?\ssrc=["'](?:%s)["'][^>]*>''' % '|'.join(re.escape(u) for u in gone), re.I)
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            if f.endswith('.js'):
                s = read(p)
                t = s
                if rel != 'common/js/consult.js':
                    # the first build injected page scripts into JS files that merely contain the text '</body>' / '<head>'
                    t = STUB.sub('', INJECTED.sub('', t))
                if 'jquery.bxslider' in f:
                    # the slider swallowed taps on phones, so banner links did nothing; swiping is given up for working links
                    t = t.replace('touchEnabled:!0', 'touchEnabled:!1')
                if t != s:
                    write(p, t); changed += 1
                continue
            if not f.endswith('.html'):
                continue
            s = read(p)
            t = s
            for where, pat, rep in RULES:
                if where in rel:
                    t = pat.sub(rep, t)
            if 'cuckoo.co.kr' in t or 'esmplus.com' in t:
                t = dead_img.sub('', t)
            if t != s:
                write(p, t); changed += 1
    return changed, removed


if __name__ == '__main__':
    print('changed %d files, removed %d' % apply(sys.argv[1]))
