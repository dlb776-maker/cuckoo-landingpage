# Third round of Cuckoo certification review fixes (2026-12, before the 지식쇼핑/파워링크 application), applied on top
# of the built site after review_fixes.py. Each rule answers one line of Cuckoo's review sheet.
#   python tools/review_fixes3.py out      (also called at the end of finalize.py)
# Safe to run again: every rule only matches the unfixed markup.
import os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# rental competitors: their names may not appear on a Cuckoo-only site
RIVAL = r'(?:LG전자|청호나이스|코웨이|SK매직|웅진코웨이|교원웰스|웰스|현대큐밍|루헨스)'

# (which files, pattern, replacement)
RULES = [
    # "현금성 사은품 노출 및 키워드 사용 금지": the keywords meta tag carried the original's '정수기 현금 지원'
    (r'', re.compile(r'정수기 현금 지원,?'), ''),
    # same line ("렌탈료 6개월 지원 등"): the '하루 30대 한정 1개월 렌탈료 지원' strip above four products
    (r'product_detail', re.compile(r'(?:<!-- 무료체험이벤트\(렌탈료지원\) 홍보 영역[^>]*-->\s*)?<div class="dc_free_month_wrap">.*?<!-- 무료체험이벤트\(렌탈료지원\) 홍보 영역 End -->', re.S), ''),
    # "대리점 이관 및 오더거래 금지": we are a 2차점 and may not recruit sub-dealers ('영업코드 발급')
    (r'product_detail', re.compile(r'<div id="partner">.*?자세히 보기</div>\s*</div>', re.S), ''),
    (r'', re.compile(r'''<li><a href=["'][^"']*["']>파트너점 모집</a></li>'''), ''),
    # "타사제품 노출 금지": gifts carrying a competitor's brand, and a spec line comparing against one
    (r'user/sub5011', re.compile(r"<ul>\s*<li class='gt_pro_nm'>" + RIVAL + r"<br>(?:(?!</ul>).)*</ul>\s*", re.S), ''),
    (r'', re.compile(r'(?:<br ?/?>\s*)*\*\s*타사 제품 : 엘지[^<]*'), ''),
    # template leftovers in comments: SK매직 seller mark, the original operator's note, a dead HQ link
    (r'', re.compile(r'<!--\s*<p class="dcSellerMark">.*?</p>\s*-->', re.S), ''),
    (r'', re.compile(r'<!-- 본사이트는 쿠쿠 총판점에서 운영하고 있는 사이트입니다 -->'), ''),
    (r'', re.compile(r"<!-- <a href='http://safekey\.cuckoorental\.co\.kr[^>]*>[^<]*</a> -->"), ''),
    # 2차점 may not call itself "본사 직계약 1차 벤더 / 쿠쿠총판", and the "실시간 접수 현황" ticker beside it is the original's
    (r'', re.compile(r'<!-- 본사 직계약 안내 \+ 실시간 접수현황 -->.*?<!-- //본사 직계약 안내 \+ 실시간 접수현황 -->', re.S), ''),
    # event strip: sub-dealer codes, and a rental-fee giveaway
    (r'', re.compile(r'<li class="dcShadow"(?:(?!</li>).)*?(?:대리점 코드 발급|렌탈료 지원 프로모션)(?:(?!</li>).)*?</li>', re.S), ''),
    (r'', re.compile(r'<a href="[^"]*sub4015[^"]*"><img src="[^"]*partner\.gif"></a>'), ''),
    # header banner image reading "영업점 모집안내 / 함께 성장할 파트너 모집"
    (r'', re.compile(r'<li><a [^>]*><img src="[^"]*1586232128_TkcRGBHg_05\.jpg"[^>]*/></a></li>'), ''),
    # we run no prize draws and give no gifts (owner, 2026-12-17): the gift catalogue, its menu entry and banners,
    # the draw banners (아이폰, 명품백, 냉장고) and the gift lines of the event strip all go
    (r'', re.compile(r"""<li><a href=['"][^'"]*sub5011\.html['"]>사은품 안내</a></li>"""), ''),
    (r'', re.compile(r"""(<a href=['"][^'"]*)sub5011(\.html['"]>이달의혜택</a>)"""), r'\1sub5014\2'),
    (r'', re.compile(r"""<li[^>]*>\s*<a href=['"][^'"]*sub5011\.html['"][^>]*>\s*<img [^>]*/?>\s*</a>\s*</li>"""), ''),
    (r'', re.compile(r'<li class="dcShadow"(?:(?!</li>).)*?(?:사은품|명품백|경품)(?:(?!</li>).)*?</li>', re.S), ''),
    (r'', re.compile(r'렌탈료 할인 & 최고급 사은품 증정 이벤트'), '렌탈료 할인 이벤트'),
    (r'', re.compile(r"(가입 후기)&nbsp;&nbsp;<span style='[^']*'>\s*<img src='[^']*crown\.png'[^>]*>\s*냉장고 추첨\s*</span>"), r'\1'),
    (r'', re.compile(r'<img src="[^"]*(?:best_top_banner|special_price)\.jpg"\s*>'), ''),
    (r'', re.compile(r'<!-- <div class=.relative_tx.(?:(?!-->).)*?추첨을 통해 경품을 드립니다\.(?:(?!-->).)*?-->', re.S), ''),
    (r'', re.compile(r'이달의 경품행사(?= \| )'), '펫용품 특별 기획전'),
    # the original's notice announcing its 명품백 draw winners
    (r'', re.compile(r'<tr[^>]*>(?:(?!</tr>).)*?board_cd/notice/wr_no/5[./](?:(?!</tr>).)*?</tr>', re.S), ''),
    (r'board/view/board_cd/notice', re.compile(r'<li>\s*<dl>(?:(?!</li>).)*?명품백 이벤트(?:(?!</li>).)*?</li>', re.S), ''),
    # side menu link the build left pointing at the members-only review board
    (r'', re.compile(r"(?<=')/user/board/lists/board_cd/reviews(?=')"), '/user/review.html'),
    # hashtags naming a deal-hunting community
    (r'', re.compile(r'<p class="tag">#뽐뿌[^<]*</p>\s*|#뽐뿌[^#<]*'), ''),
    # month names printed by the original's server go stale on the 1st; the offers themselves carry over
    (r'', re.compile(r'\d{1,2}월 (?=특가할인|특별 할인가|특별 프로모션|특급 혜택|프로모션 할인)'), '이달의 '),
    (r'', re.compile(r'\d{1,2}월 (?=지금 가장 핫)'), ''),
    (r'', re.compile(r'(class="sale_per">)\d{1,2}월(?=<br>)'), r'\1이달'),
    (r'', re.compile(r'■\s*\d{2}년\s*\d{1,2}월\s*프로모션'), '■ 이달의 프로모션'),
    (r'', re.compile(r'~\d{4}년 \d{1,2}월 \d{1,2}일까지 (?=월 [\d,]+원 할인)'), ''),
    # structured data pointed at a logo file the original never uploaded
    (r'product_detail', re.compile(r',\s*"logo": "[^"]*ftcuckoo3\.png"'), ''),
    (r'product_detail', re.compile(r'<!-- 무료체험이벤트\(렌탈료지원\)[^>]*-->'), ''),
    # a date printed by the original's server goes stale the day after a rebuild
    (r'product_detail', re.compile(r'(<span class="breath">)\d+월 \d+일 \([월화수목금토일]\) (단, 하루만!</span>)'), r'\1\2'),
    # the terms and the privacy policy named Cuckoo HQ as the party; the operator is us
    (r'user/clause_', re.compile(r"'?쿠쿠홈시스'?(?!\s*(?:공식|제품|렌탈))"), '주식회사 파이브스톤'),
]

# customers' reviews name the brand they switched from; shown here as '타사'
REVIEW_FILES = re.compile(r'user/review|user/product_detail|mock/ajax_rev_list_html|user/best_product|user/sale_product|index\.html$|user\.html$')
REVIEW_WORDS = [
    (re.compile(r'웅진\s?코웨이|코웨이|웅진|청호나이스|청호|SK매직|sk매직|에스케이매직|엘지|교원\s?웰스'), '타사'),
    (re.compile(r'LG(?=\s?(?:정수기|꺼|거|제품|퓨리|공기|에서|보다|랑|는|를|도|것))'), '타사'),
]

REMOVE = [
    'user/sub5011.html',                                      # 사은품 안내 page (its detail popups: REMOVE_DIRS)
    'modules/user/img/skin01/sub/best_top_banner.jpg',        # prize-draw banners
    'modules/user/img/skin01/sub/special_price.jpg',
    'user/board/view/board_cd/notice/wr_no/5.html',
    'user/sub4015.html',                                      # 파트너점 모집 page
    'modules/user/img/partner_bg.jpg',
    'modules/user/img/skin01/common/logo_mark.gif',           # SK매직 seller marks from the template
    'modules/user/img/skin01/common/ftSellerMark.png',
]


# whole folders: gift detail popups, and the staff-only table of "고객최대 지원금" per contract the original served publicly
REMOVE_DIRS = ['user/sub5011', 'mock/term_list_table_adm', 'user/board/view/board_cd/notice/wr_no/5']


def drop_div(s, opening):
    """Removes each <div> that starts with `opening`, through its matching </div>."""
    while True:
        i = s.find(opening)
        if i < 0:
            return s
        depth = 0
        for m in re.finditer(r'<div\b|</div>', s[i:]):
            depth += 1 if m[0] != '</div>' else -1
            if depth == 0:
                s = s[:i] + s[i + m.end():]
                break
        else:
            return s


def gift_tab(s):
    """The mid-page slider lost its gift slide; drop that slide's tab and renumber the rest."""
    def fix(m):
        if '최고급사은품' not in m[0]:
            return m[0]
        body = re.sub(r"<li><a data-slide-index='\d+'[^>]*>최고급사은품</a></li>", '', m[0])
        n = iter(range(99))
        return re.sub(r"data-slide-index='\d+'", lambda _: "data-slide-index='%d'" % next(n), body)
    return re.sub(r"<ul class='dcMidEventPager[^>]*>.*?</ul>", fix, s, flags=re.S)


def read(p):
    return open(p, encoding='utf-8', errors='surrogateescape').read()


def write(p, s):
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)


def esc(s):
    """The same text as it appears inside a JSON string with \\uXXXX escapes."""
    return ''.join('\\u%04x' % ord(c) if ord(c) > 127 else c for c in s)


def apply(root):
    changed = removed = 0
    for rel in REMOVE:
        p = os.path.join(root, *rel.split('/'))
        if os.path.isfile(p):
            os.remove(p); removed += 1
    for rel in REMOVE_DIRS:
        p = os.path.join(root, *rel.split('/'))
        if os.path.isdir(p):
            shutil.rmtree(p); removed += 1
    shutil.copyfile(os.path.join(HERE, 'catalog.js'), os.path.join(root, 'common', 'js', 'catalog.js'))  # live delivery dates
    for d, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith(('.html', '.json')):
                continue
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            s = read(p)
            t = s
            if f.endswith('.html'):
                for where, pat, rep in RULES:
                    if where in rel:
                        t = pat.sub(rep, t)
                t = gift_tab(t)
            if 'product_detail' in rel and f.endswith('.html'):  # staff layer: commission notes and cash support per contract
                t = drop_div(t, '<div id ="table_bax">')
            if f.endswith('.json'):  # the month heading inside product notes, as text or as \uXXXX escapes
                t = re.sub(r'■\s*\d{2}년\s*\d{1,2}월\s*프로모션', '■ 이달의 프로모션', t)
                t = re.sub(re.escape(esc('■')) + r' *\d{2}' + re.escape(esc('년')) + r' *\d{1,2}' + re.escape(esc('월')) + ' *' + re.escape(esc('프로모션')), lambda m: esc('■ 이달의 프로모션'), t)
            if 'mock/ajax_prod_term_info_hwi' in rel:  # the original's back-office columns: who edited the row, from where
                t = re.sub(r'"(insert_info|update_info|term_accept)":"[^"]*"', r'"\1":""', t)
            if REVIEW_FILES.search(rel):
                for pat, rep in REVIEW_WORDS:
                    t = pat.sub(rep, t)
                    if f.endswith('.json'):  # the same words as \uXXXX escapes
                        for w in set(re.findall(r'[가-힣]+', pat.pattern)):
                            t = t.replace(esc(w), esc(rep))
            if t != s:
                write(p, t); changed += 1
    return changed, removed


if __name__ == '__main__':
    print('changed %d files, removed %d' % apply(sys.argv[1]))
