"""Dựng web tĩnh Du Học Hải Dương từ content/data.json.

  python3 scripts/build.py            -> dist/     (bản chạy thật, link đẹp /truong-hoc/abc/)
  python3 scripts/build.py --preview  -> preview/  (bản xem thử, link trỏ thẳng index.html, không ảnh ngoài)

Mọi đường link cũ của WordPress được giữ nguyên để không mất thứ hạng Google.
"""
import datetime as dt
import html
import json
import re
import sys
import shutil
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent.parent
PREVIEW = '--preview' in sys.argv
OUT = ROOT / ('preview' if PREVIEW else 'dist')
SITE = 'https://duhochaiduong.vn'
SIGNUP = 'https://duhochaiduong.com/dang-ky?kenh=website'
PHONE, PHONE_TEL = '0912.434.666', '0912434666'
ZALO = 'https://zalo.me/0934888378'
FACEBOOK = 'https://www.facebook.com/duhochaiduonng'
EMAIL = 'contact@duhochaiduong.vn'
ADDRESS = 'Số 107 Bạch Năng Thi, phường Tân Hưng, Hải Phòng'
MAP = 'https://www.google.com/maps/search/?api=1&query=' + quote('Công ty cổ phần du học Hải Dương')
# Ảnh: khi có thư mục wp-content/uploads thì đặt cùng đường dẫn trên web mới.
IMG_BASE = ''  # '' = giữ link ảnh tuyệt đối hiện tại; sẽ đổi khi nhận ảnh
TODAY = dt.date.today().isoformat()
MARKET = {'korea': 'Hàn Quốc', 'taiwan': 'Đài Loan'}
PROGRAMS = {'taiwan_language': 'Hệ ngôn ngữ', 'taiwan_1_4': 'Hệ 1+4', 'taiwan_bachelor': 'Đại học',
            'taiwan_master': 'Thạc sĩ', 'taiwan_vhvl': 'Vừa học vừa làm', 'korea_language': 'Học tiếng (D-4)',
            'korea_bachelor': 'Đại học (D-2)', 'korea_master': 'Thạc sĩ'}

shutil.rmtree(OUT, ignore_errors=True)
data = json.loads((ROOT / 'content' / 'data.json').read_text(encoding='utf-8'))
import hashlib
# Số phiên bản cho CSS/JS: đổi nội dung là đổi link, điện thoại không dùng bản cũ đã lưu
VER = hashlib.md5(b''.join((ROOT / 'static' / f).read_bytes() for f in ('site.css', 'site.js'))).hexdigest()[:8]
ATT = data['attachments']
CATS = data['categories']
ITEMS = data['items']

# Bài viết đăng từ phần mềm duhochaiduong.com (mục "Bài viết web"): content/posts/*.json
# - path trùng bài cũ: ghi đè (sửa bài cũ) · path mới: thêm bài · status "hidden": gỡ khỏi web
KIND_TYPE = {'kr_guide': 'dhhd_kr_guide', 'tw_guide': 'dhhd_tw_guide', 'news': 'dhhd_news', 'post': 'post',
             'admission': 'dhhd_admission', 'school': 'dhhd_school'}
HIDDEN_POSTS = []
for _f in sorted((ROOT / 'content' / 'posts').glob('*.json')) if (ROOT / 'content' / 'posts').exists() else []:
    try:
        _p = json.loads(_f.read_text(encoding='utf-8'))
    except ValueError:
        print('Bỏ qua tệp bài lỗi:', _f.name)
        continue
    _path = str(_p.get('path') or '').strip('/') + '/'
    if _path == '/' or '..' in _path:
        continue
    _old = next((i for i in ITEMS if i['path'] == _path), None)
    if _p.get('status') == 'hidden':
        if _old:
            ITEMS.remove(_old)
        HIDDEN_POSTS.append(_path)
        continue
    _rec = _old or {'id': 'web-' + _f.stem, 'type': KIND_TYPE.get(_p.get('kind'), 'post'), 'path': _path, 'categories': [],
                    'tags': [], 'topics': [], 'seo_title': '', 'seo_desc': '', 'image': '', 'excerpt': ''}
    if not _old:
        ITEMS.append(_rec)
    _rec['edited'] = True
    if _rec['type'] == 'dhhd_school':  # trang trường: thêm mới hoặc sửa nội dung
        _sc = _rec.setdefault('school', {'market': '', 'vi_name': '', 'local_name': '', 'english_name': '', 'city': '', 'region': '',
                                         'school_type': '', 'website': '', 'intro': '', 'programs': [], 'admissions_open': False,
                                         'featured': False, 'logo': '', 'banner': ''})
        if _p.get('title'):
            _sc['vi_name'] = _p['title']
        if _p.get('market') in ('korea', 'taiwan'):
            _sc['market'] = _p['market']
        if _p.get('image'):
            _sc['banner'] = _p['image']
    _rec.update({k: v for k, v in {
        'title': _p.get('title'), 'body': _p.get('html'), 'excerpt': _p.get('excerpt'), 'image': _p.get('image'),
        'seo_title': _p.get('seoTitle'), 'seo_desc': _p.get('seoDesc'), 'date': _p.get('date'), 'modified': _p.get('modified'),
        'market': _p.get('market'), 'source': _p.get('source'),
    }.items() if v not in (None, '')})
pages_written = []  # (path, lastmod, priority)
redirects = []      # (old, new)


# ---------------- tiện ích ----------------
def esc(s):
    return html.escape(s or '', quote=True)


def disk(path):
    """Tên thư mục trên đĩa. Bản xem thử chỉ dùng ký tự ASCII."""
    if PREVIEW:
        path = re.sub(r'[^a-zA-Z0-9\-/]', '', path)
    return path


# Bản xem thử chỉ đăng một số trang tiêu biểu; link khác dẫn tới trang giải thích.
PREVIEW_PAGES = {'', 'tim-truong/', 'du-hoc-han-quoc/', 'du-hoc-dai-loan/', 'tuyen-sinh/', 'gioi-thieu/', 'lien-he/', 'thu-vien/',
                 'du-hoc-han-quoc/truong-dai-hoc-han-quoc/', 'du-hoc-dai-loan/truong-hoc/',
                 'du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'du-hoc-dai-loan/kinh-nghiem-du-hoc/',
                 'truong-hoc/dai-hoc-quoc-gia-kyungpook/', 'truong-hoc/dai-hoc-khoa-hoc-ky-thuat-quoc-lap-dai-bac/',
                 'truong-hoc/dai-hoc-ajou/',
                 'du-hoc-dai-loan/kinh-nghiem/arc-dai-loan-du-hoc-sinh-dang-ky-gia-han-doi-dia-chi/',
                 'du-hoc-han-quoc/cam-nang/d4-1-hay-d2-nen-chon-he-nao/', 'he-thong-giao-duc-dai-loan/', 'chua-co/'}


def href(frm, to):
    """Link tương đối từ trang `frm` tới trang `to` (cả hai dạng 'a/b/')."""
    if PREVIEW and to not in PREVIEW_PAGES:
        to = 'chua-co/'
    to = disk(to)
    up = '../' * disk(frm).count('/')
    target = up + to
    if PREVIEW:
        return (target or './') + 'index.html'
    return quote(target, safe='/-_.~') or './'


def asset(frm, name):
    return '../' * disk(frm).count('/') + name


PUBLIC = ROOT / 'public'


def img_url(u):
    """Ảnh đã tải về thư mục public/ thì dùng đường dẫn trên web mới (giữ đúng đường dẫn cũ)."""
    if not u:
        return ''
    if '/wp-content/uploads/' in u:
        rel = u[u.index('/wp-content/uploads/'):]
        if (PUBLIC / unquote(rel).lstrip('/')).exists():
            return rel
        if IMG_BASE:
            return IMG_BASE + rel
    return u


def plain(s):
    s = re.sub(r'\[[^\]]*\]', ' ', s or '')
    s = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def clip(s, n=158):
    s = plain(s)
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(' ', 1)[0]
    return cut.rstrip(',.;:') + '…'


def vn_date(iso):
    try:
        y, m, d = iso.split('-')
        return f'{d}/{m}/{y}'
    except ValueError:
        return iso


BLOCK = r'(?:p|h[1-6]|ul|ol|li|table|thead|tbody|tr|td|th|blockquote|figure|figcaption|div|section|article|pre|hr|img|iframe)'


def autop(s):
    """Thêm thẻ <p> cho đoạn văn chưa có, giống wpautop của WordPress."""
    s = s.replace('\r', '')
    out = []
    for block in re.split(r'\n\s*\n', s):
        b = block.strip()
        if not b:
            continue
        if re.match(r'<' + BLOCK + r'[\s>/]', b, re.I) or re.match(r'</' + BLOCK, b, re.I):
            # văn bản trơn nằm giữa các thẻ khối vẫn được bọc <p>
            parts = re.split(r'(<(?:h[1-6]|ul|ol|table|blockquote|figure|div|pre)[\s\S]*?</(?:h[1-6]|ul|ol|table|blockquote|figure|div|pre)>|<hr\s*/?>|<iframe[\s\S]*?</iframe>)', b, flags=re.I)
            for part in parts:
                p = part.strip()
                if not p:
                    continue
                if re.match(r'<' + BLOCK + r'[\s>/]', p, re.I) or re.match(r'</', p):
                    out.append(p)
                else:
                    out.append('<p>' + p.replace('\n', '<br>') + '</p>')
        else:
            out.append('<p>' + b.replace('\n', '<br>') + '</p>')
    return '\n'.join(out)


def clean_body(s):
    """Bỏ shortcode của giao diện Flatsome, style rác, script; giữ chữ và ảnh."""
    s = s or ''
    s = re.sub(r'<(script|style|noscript)[\s\S]*?</\1>', '', s, flags=re.I)
    s = re.sub(r'<!--[\s\S]*?-->', '', s)

    def cap(m):
        inner = m.group(1)
        img = re.search(r'<img[^>]*>', inner)
        text = plain(re.sub(r'<img[^>]*>', '', inner))
        return f'<figure>{img.group(0) if img else ""}<figcaption>{esc(text)}</figcaption></figure>' if img else ''
    s = re.sub(r'\[caption[^\]]*\]([\s\S]*?)\[/caption\]', cap, s)
    s = re.sub(r'\[ux_image[^\]]*\bid="(\d+)"[^\]]*\]', lambda m: f'<img src="{ATT.get(m.group(1), "")}" alt="">' if ATT.get(m.group(1)) else '', s)
    s = re.sub(r'\[/?[a-zA-Z_][^\]]*\]', '', s)  # mọi shortcode còn lại
    s = re.sub(r'\s(style|class|id|data-[a-z-]+|width|height|align|loading|decoding|sizes|srcset)="[^"]*"', '', s)
    s = re.sub(r'<span>([\s\S]*?)</span>', r'\1', s)
    s = re.sub(r'<span>([\s\S]*?)</span>', r'\1', s)
    s = re.sub(r'<h1(\s|>)', r'<h2\1', s).replace('</h1>', '</h2>')
    s = re.sub(r'</?(article|section|font|center)[^>]*>', '', s)
    s = re.sub(r'(<img\b[^>]*?)\s*/?>', lambda m: m.group(1) + ' loading="lazy">', s)
    if PREVIEW:  # khung xem thử không tải được ảnh ngoài
        s = re.sub(r'<figure>\s*<img[^>]*>\s*<figcaption>[\s\S]*?</figcaption></figure>', '', s)
        s = re.sub(r'<img[^>]*>', '', s)
        s = re.sub(r'<iframe[\s\S]*?</iframe>', '', s)
    else:
        s = re.sub(r'src="(https?://duhochaiduong\.vn/wp-content/uploads/[^"]+)"', lambda m: f'src="{img_url(m.group(1))}"', s)
        s = re.sub(r'<iframe(?![^>]*youtube)[\s\S]*?</iframe>', '', s)
    s = re.sub(r'<p>\s*(&nbsp;|\s)*\s*</p>', '', autop(s))
    s = re.sub(r'(<a\s[^>]*href="https?://(?!duhochaiduong\.vn)[^"]*")', r'\1 rel="noopener" target="_blank"', s)
    return s.strip()


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


ORG = {
    '@context': 'https://schema.org', '@type': 'EducationalOrganization', '@id': SITE + '/#org',
    'name': 'Công ty CP Du Học Hải Dương', 'alternateName': 'Du Học Hải Dương', 'url': SITE + '/',
    'slogan': 'Định Hướng Tương Lai', 'telephone': '+84912434666', 'email': EMAIL,
    'address': {'@type': 'PostalAddress', 'streetAddress': '107 Bạch Năng Thi, phường Tân Hưng',
                'addressLocality': 'Hải Phòng', 'addressCountry': 'VN'},
    'sameAs': [FACEBOOK],
}

NAV = [
    ('', 'Trang chủ', 'i-home'),
    ('tim-kiem/', 'Tìm kiếm', 'i-search'),
    ('tuyen-sinh/', 'Lịch tuyển sinh', 'i-cal'),
    ('thu-vien/', 'Cẩm nang', 'i-book'),
]
SHORTCUTS = [
    ('du-hoc-han-quoc/', 'Du học Hàn Quốc', 'kr'), ('du-hoc-dai-loan/', 'Du học Đài Loan', 'tw'),
    ('tim-truong/', 'Tìm trường', 'bl'), ('tuyen-sinh/', 'Lịch tuyển sinh', 'gr'),
    ('du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'Cẩm nang Hàn Quốc', 'kr'), ('du-hoc-dai-loan/kinh-nghiem-du-hoc/', 'Kinh nghiệm Đài Loan', 'tw'),
    ('hoc-bong-chi-phi/', 'Học bổng & chi phí', 'yl'), ('ho-so-visa/', 'Hồ sơ & visa', 'bl'),
    ('gioi-thieu/', 'Giới thiệu', 'gr'), ('lien-he/', 'Liên hệ', 'yl'),
]
SC_ICON = {'du-hoc-han-quoc/': 'i-pin', 'du-hoc-dai-loan/': 'i-pin', 'tim-truong/': 'i-search', 'tuyen-sinh/': 'i-cal',
           'du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/': 'i-book', 'du-hoc-dai-loan/kinh-nghiem-du-hoc/': 'i-book',
           'hoc-bong-chi-phi/': 'i-coin', 'ho-so-visa/': 'i-doc', 'gioi-thieu/': 'i-info', 'lien-he/': 'i-phone'}
def mark(frm, size=256):
    return f'<img src="{asset(frm, "assets/img/mark-256.png")}" alt="Du Học Hải Dương" width="{size}" height="{size}" loading="lazy">'


BANNERS = {'korea': 'banner-han-quoc', 'taiwan': 'banner-dai-loan'}


def banner_img(frm, key, alt, eager=False):
    b = BANNERS[key]
    return (f'<picture><source type="image/webp" srcset="{asset(frm, f"assets/img/{b}-800.webp")} 800w, {asset(frm, f"assets/img/{b}-1280.webp")} 1280w" sizes="(max-width:700px) 100vw, 680px">'
            f'<img src="{asset(frm, f"assets/img/{b}.jpg")}" alt="{esc(alt)}" width="1200" height="602"{"" if eager else " loading=lazy"}></picture>')
SYMBOLS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-home" viewBox="0 0 24 24"><path d="M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="m20 20-4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-cal" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 10h18M8 3v4M16 3v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-book" viewBox="0 0 24 24"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 21V5M8 7h7" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></symbol>
<symbol id="i-chat" viewBox="0 0 24 24"><path d="M12 3C6.5 3 2.5 6.8 2.5 11.6c0 2.6 1.2 4.9 3.1 6.5V22l3.4-1.9c.9.3 1.9.4 3 .4 5.5 0 9.5-3.8 9.5-8.6S17.5 3 12 3z" fill="currentColor"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24"><path d="M6 3h3l2 5-2 1a11 11 0 0 0 6 6l1-2 5 2v3a2 2 0 0 1-2 2A17 17 0 0 1 4 5a2 2 0 0 1 2-2z" fill="currentColor"/></symbol>
<symbol id="i-plane" viewBox="0 0 24 24"><path d="M2 13l8-1 5-8h3l-3 8 5 1 2-3h2l-1 5 1 5h-2l-2-3-5 1 3 8h-3l-5-8-8-1z" fill="currentColor"/></symbol>
<symbol id="i-doc" viewBox="0 0 24 24"><path d="M6 2.5h8l4.5 4.5v14.5H6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M9 12h6.5M9 16h6.5M9 8h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-coin" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M14.6 9.2c-.5-1-1.4-1.5-2.6-1.5-1.6 0-2.6.8-2.6 2s1 1.6 2.6 2 2.7.8 2.7 2.1-1.1 2.1-2.7 2.1c-1.2 0-2.2-.5-2.7-1.5M12 6v1.7M12 16.3V18" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></symbol>
<symbol id="i-cap" viewBox="0 0 24 24"><path d="M1 9l11-5 11 5-11 5z" fill="currentColor"/><path d="M6 11v5c3 2.5 9 2.5 12 0v-5" fill="currentColor" opacity=".75"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21.5s-6.5-6.4-6.5-11.3a6.5 6.5 0 0 1 13 0c0 4.9-6.5 11.3-6.5 11.3z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><circle cx="12" cy="10" r="2.4" fill="currentColor"/></symbol>
<symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 11v6M12 7.5v.5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></symbol>
<symbol id="i-mail" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="m4 7 8 6 8-6" fill="none" stroke="currentColor" stroke-width="2"/></symbol>
<symbol id="i-school" viewBox="0 0 24 24"><path d="M12 3 2 8l10 5 10-5z" fill="currentColor"/><path d="M5 10v7h14v-7M9 17v-4h6v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</defs></svg>"""


def bul_status(b):
    d = b['bulletin']['deadline']
    if d and d < TODAY:
        return 'Đã đóng', 'closed'
    return ('Đang nhận hồ sơ', 'open') if d else ('Liên hệ', 'open')


def right_rail(path):
    open_b = [b for b in bulletins if bul_status(b)[1] == 'open'][:4] or bulletins[:4]
    bl = ''.join(f'<a class="mini" href="{href(path, b["path"])}"><i class="av sm gr"><svg><use href="#i-cal"/></svg></i><span><b>{esc(b["bulletin"]["school_name"] or b["title"])}</b><small>{esc(' · '.join(x for x in [b['bulletin']['program'], ('kỳ ' + b['bulletin']['intake']) if b['bulletin']['intake'] else '', bul_status(b)[0]] if x))}</small></span></a>' for b in open_b)
    return f"""<aside class="rail-r">
<section class="box"><h3>Liên hệ tư vấn</h3>
<a class="mini" href="tel:{PHONE_TEL}"><i class="av sm bl"><svg><use href="#i-phone"/></svg></i><span><b>{PHONE}</b><small>Gọi trực tiếp</small></span></a>
<a class="mini" href="{ZALO}" rel="noopener"><i class="av sm bl"><svg><use href="#i-chat"/></svg></i><span><b>Zalo 0934 888 378</b><small>Nhắn tin tư vấn</small></span></a>
<a class="mini" href="{MAP}" rel="noopener"><i class="av sm bl"><svg><use href="#i-pin"/></svg></i><span><b>Văn phòng Hải Phòng</b><small>107 Bạch Năng Thi, Tân Hưng</small></span></a>
<a class="btn wide" href="{SIGNUP}" rel="noopener">Đăng ký tư vấn miễn phí</a></section>
{f'<section class="box"><h3>Tuyển sinh</h3>{bl}<a class="seeall" href="{href(path, "tuyen-sinh/")}">Xem lịch tuyển sinh</a></section>' if bl else ''}
</aside>"""


def layout(path, title, desc, body, *, crumbs=None, ld=None, image='', kind='website', noindex=False, canonical=None, wide=False):
    canon = SITE + '/' + quote(canonical if canonical is not None else path, safe='/-_.~')
    full_title = title if 'Du Học Hải Dương' in title or 'Du học Hải Dương' in title else f'{title} | Du Học Hải Dương'
    lds = list(ld or [])
    if crumbs:
        lds.append({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + '/' + quote(p, safe='/-_.~')}
            for i, (p, n) in enumerate([('', 'Trang chủ')] + crumbs)]})
    crumb_html = ''
    if crumbs:
        links = [f'<a href="{href(path, "")}">Trang chủ</a>'] + [
            (f'<a href="{href(path, p)}">{esc(n)}</a>' if i < len(crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>')
            for i, (p, n) in enumerate(crumbs)]
        crumb_html = '<nav class="crumbs" aria-label="Đường dẫn">' + '<i>›</i>'.join(links) + '</nav>'

    def active(p):
        if p == '':
            return path == ''
        if p == 'tim-kiem/':
            return path.startswith(('tim-kiem', 'tim-truong', 'truong-hoc'))
        if p == 'tim-truong/':
            return path.startswith('tim-truong') or path.startswith('truong-hoc') or 'truong' in path
        if p == 'thu-vien/':
            return path.startswith('thu-vien') or 'cam-nang' in path or 'kinh-nghiem' in path
        return path.startswith(p)
    tabs = ''.join(f'<a href="{href(path, p)}" title="{n}"{" aria-current=page" if active(p) else ""}><svg><use href="#{ic}"/></svg><span>{n}</span></a>' for p, n, ic in NAV)
    shortcuts = ''.join(f'<a href="{href(path, p)}"{" aria-current=page" if path == p else ""}><i class="av sm {c}"><svg><use href="#{SC_ICON[p]}"/></svg></i>{n}</a>' for p, n, c in SHORTCUTS)
    og_img = img_url(image) or SITE + '/assets/img/banner-dai-loan.jpg'
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
{'<meta name="claude:search" content="Bản xem thử website mới của trung tâm tư vấn du học Hàn Quốc và Đài Loan, bố cục giống trang Facebook: nền xám nhạt, thẻ trắng, cột lối tắt bên trái, cột liên hệ bên phải. Có trang chủ dạng trang doanh nghiệp, danh bạ trường có bộ lọc, cẩm nang và lịch tuyển sinh.">' if PREVIEW else ''}
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
{'<meta name="robots" content="noindex,follow">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'}
<meta property="og:locale" content="vi_VN">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Du Học Hải Dương">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{esc(og_img)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<link rel="icon" type="image/png" sizes="48x48" href="{asset(path, 'assets/img/favicon-48.png')}">
<link rel="apple-touch-icon" href="{asset(path, 'apple-touch-icon.png')}">
<link rel="stylesheet" href="{asset(path, 'assets/site.css')}?v={VER}">
{''.join(jsonld(x) for x in lds)}
</head>
<body>
{SYMBOLS}
<a class="skip" href="#main">Bỏ qua menu</a>
<header class="top">
 <div class="bar">
  <a class="brand" href="{href(path, '')}" aria-label="Du Học Hải Dương - Trang chủ"><img class="logo" src="{asset(path, 'assets/img/logo.webp')}" alt="Du Học Hải Dương - Định Hướng Tương Lai" width="149" height="44"><img class="logo-sm" src="{asset(path, 'assets/img/mark-256.png')}" alt="" width="40" height="40"></a>
  <form class="hsearch" action="{href(path, 'tim-kiem/')}" method="get" role="search"><svg aria-hidden="true"><use href="#i-search"/></svg><input name="q" type="search" placeholder="Tìm trường, bài cẩm nang…" aria-label="Tìm trường và bài viết"></form>
  <nav class="tabs-top" aria-label="Menu chính">{tabs}</nav>
  <div class="acts"><a class="btn sm" href="{SIGNUP}" rel="noopener">Đăng ký tư vấn</a><a class="round" href="tel:{PHONE_TEL}" aria-label="Gọi {PHONE}"><svg><use href="#i-phone"/></svg></a><a class="round" href="{ZALO}" rel="noopener" aria-label="Nhắn Zalo"><svg><use href="#i-chat"/></svg></a></div>
 </div>
</header>
<div class="shell{' wide' if wide else ''}">
<aside class="rail-l" aria-label="Lối tắt"><nav class="shortcuts">{shortcuts}</nav></aside>
<main id="main" class="center">
{crumb_html}
{body}
<footer class="foot">
 <p class="flinks"><a href="{href(path, 'gioi-thieu/')}">Giới thiệu</a><a href="{href(path, 'lien-he/')}">Liên hệ</a><a href="{FACEBOOK}" rel="noopener">Facebook</a><a href="http://hdhangul.com" rel="noopener">Học tiếng Hàn</a><a href="https://www.hdhanzi.com/" rel="noopener">Học tiếng Trung</a></p>
 <p>© {TODAY[:4]} Công ty CP Du Học Hải Dương · {ADDRESS}</p>
</footer>
</main>
{right_rail(path)}
</div>
<script src="{asset(path, 'assets/site.js')}?v={VER}" defer></script>
</body>
</html>"""


def write(path, html_text, lastmod=TODAY, priority='0.6', sitemap=True):
    if PREVIEW and path not in PREVIEW_PAGES:
        return
    d = OUT / disk(path)
    d.mkdir(parents=True, exist_ok=True)
    (d / 'index.html').write_text(html_text, encoding='utf-8')
    if sitemap:
        pages_written.append((path, lastmod, priority))


def redirect(old, new):
    redirects.append((old, new))
    if PREVIEW:
        return
    # trang dự phòng nếu máy chủ không đọc file _redirects
    d = OUT / disk(old)
    d.mkdir(parents=True, exist_ok=True)
    target = SITE + '/' + quote(new, safe='/-_.~')
    (d / 'index.html').write_text(f'<!DOCTYPE html><meta charset="utf-8"><link rel="canonical" href="{target}"><meta http-equiv="refresh" content="0;url={target}"><title>Đã chuyển</title><a href="{target}">Trang đã chuyển</a>', encoding='utf-8')


# ---------------- dữ liệu ----------------
by_type = {}
for r in ITEMS:
    by_type.setdefault(r['type'], []).append(r)
for v in by_type.values():
    v.sort(key=lambda r: r['date'], reverse=True)

schools = by_type.get('dhhd_school', [])
posts = by_type.get('post', [])
kr_guides = by_type.get('dhhd_kr_guide', [])
tw_guides = by_type.get('dhhd_tw_guide', [])
news = [n for n in by_type.get('dhhd_news', []) if len(plain(n['body'])) > 200 and re.search('[a-zA-ZÀ-ỹ]', n['title'])]
bulletins = [b for b in by_type.get('dhhd_bulletin', []) if b['title']]
admissions = by_type.get('dhhd_admission', [])
pages = {p['path']: p for p in by_type.get('page', [])}

# Trường Hàn Quốc nhưng nội dung lại là của một trường Đài Loan (lỗi đồng bộ trên web cũ)
for s in schools:
    sc = s['school']
    s['mixed'] = not s.get('edited') and sc['market'] == 'korea' and ('Study in Taiwan' in s['body'] or 'Đài Loan' in s['body'])
    s['name'] = sc['vi_name'] or s['title']
    _dup = re.match(r'^(.{8,}?)\s*\1$', s['name'])  # tên bị lặp đôi trong dữ liệu cũ
    if _dup:
        s['name'] = _dup.group(1).strip()
issues = [s for s in schools if s['mixed']]


# Bài "Thông tin đại học X: điều kiện, ngành học, học phí" là nội dung trường, không phải cẩm nang:
# gộp vào trang trường tương ứng, link cũ chuyển 301 về trang trường.
def _core(x):
    x = x.strip('/').split('/')[-1]
    x = re.sub(r'^(moi-nhat-)?(hong-tin|thong-tin)-', '', x)
    x = re.sub(r'^truong-', '', x)
    x = re.sub(r'-dieu-kien-nganh-hoc-hoc-phi.*$', '', x)
    x = re.sub(r'-(han-quoc|dai-loan)(-.*)?$', '', x)
    return re.sub(r'-\d+$', '', x)


_by_core = {}
for s in schools:
    _by_core.setdefault(_core(s['path']), s)
SCHOOL_POST = {}
school_info_posts = []
for p in posts:
    if not re.search(r'(^|-)thong-tin-|dieu-kien-nganh-hoc-hoc-phi', p['path']):
        continue
    name = re.sub(r'^(Mới nhất[:\s-]*)?(Thông tin|Hông tin)\s+', '', p['title'], flags=re.I)
    name = re.split(r'\s*[–:\-|(]\s*|\s+điều kiện', name, maxsplit=1, flags=re.I)[0].strip()
    if not re.match(r'(Đại học|Cao đẳng|Học viện|Viện|Trường)', name, re.I):
        continue  # ví dụ bài học bổng HES: vẫn là cẩm nang
    c = _core(p['path'])
    hit = _by_core.get(c)
    if not hit:
        toks = set(c.split('-'))
        cands = [v for k, v in _by_core.items() if set(k.split('-')) == toks or (len(toks) > 2 and toks <= set(k.split('-')))]
        hit = cands[0] if len(cands) == 1 else None
    school_info_posts.append(p)
    if hit and hit['path'] not in SCHOOL_POST:
        SCHOOL_POST[hit['path']] = p
        redirect(p['path'], hit['path'])
    else:
        # chưa có trang trường: biến chính bài này thành trang trường mới, giữ nguyên link
        name = re.sub(r'\s+(Hàn Quốc|Đài Loan)$', '', name)
        new = dict(p, type='dhhd_school', mixed=False, name=name, title=name,
                   school={'market': 'taiwan' if 'dai-loan' in p['path'] else 'korea', 'vi_name': name, 'local_name': '', 'english_name': '',
                           'city': '', 'region': '', 'school_type': '', 'website': '', 'intro': '', 'programs': [],
                           'admissions_open': False, 'featured': False, 'logo': '', 'banner': ''})
        schools.append(new)
        SCHOOL_POST[new['path']] = p
posts = [p for p in posts if p not in school_info_posts]


def school_desc(s):
    sc = s['school']
    if s['seo_desc']:
        return s['seo_desc']
    base = sc['intro'] or ''
    if base:
        return clip(base)
    return clip(f"Thông tin {s['name']} ({MARKET.get(sc['market'], '')}): giới thiệu, hệ đào tạo và kỳ tuyển sinh. Tư vấn miễn phí tại Du Học Hải Dương.")


def item_desc(r):
    return r['seo_desc'] or r['excerpt'] and clip(r['excerpt']) or clip(r['body'])


# ---------------- khối giao diện ----------------
GRADS = [('#ff5f6d', '#ffc371'), ('#2193b0', '#6dd5ed'), ('#11998e', '#38ef7d'), ('#fa709a', '#fee140'),
         ('#f7971e', '#ffd200'), ('#ee0979', '#ff6a00'), ('#1f6feb', '#4facfe'), ('#00b09b', '#96c93d'), ('#ff512f', '#f09819')]


def grad(seed):
    h = sum(ord(c) * (i + 1) for i, c in enumerate(seed))
    a, b = GRADS[h % len(GRADS)]
    return f'--a:{a};--b:{b}'


def topic_icon(title):
    t = title.lower()
    for words, ic in ((('visa', 'arc', 'hồ sơ', 'checklist', 'thủ tục', 'đăng ký'), 'doc'), (('học bổng', 'chi phí', 'học phí', 'ngân', 'tài chính', 'làm thêm', 'bảo hiểm'), 'coin'),
                      (('bay', 'nhập cảnh', 'sân bay', 'twac'), 'plane'), (('topik', 'tocfl', 'tiếng', 'học'), 'book'), (('tốt nghiệp', 'việc', 'nghề'), 'cap')):
        if any(w in t for w in words):
            return ic
    return 'pin'


def tags_html(*tags):
    return '<p class="tags">' + ''.join(f'<span class="{c}">{esc(t)}</span>' for t, c in tags if t) + '</p>'


def card(frm, r, label=''):
    pic = f'<img src="{esc(img_url(r["image"]))}" alt="" loading="lazy">' if r.get('image') and not PREVIEW else ''
    country = 'Hàn Quốc' if r['type'] == 'dhhd_kr_guide' else 'Đài Loan' if r['type'] == 'dhhd_tw_guide' else ''
    kind = {'dhhd_kr_guide': 'cẩm nang', 'dhhd_tw_guide': 'cẩm nang', 'dhhd_news': 'tin tức', 'dhhd_admission': 'tuyển sinh'}.get(r['type'], 'bài viết')
    t = tags_html((kind, 'k'), (label if label and label != country else '', ''), (country, 'kr' if country == 'Hàn Quốc' else 'tw'))
    return (f'<article class="item"><a href="{href(frm, r["path"])}">'
            f'<div class="imeta"><i class="pav-sm">{mark(frm)}</i><b>Du Học Hải Dương</b><span>{vn_date(r["modified"])}</span></div>'
            f'<div class="ibody{" haspic" if pic else ""}"><div class="itext"><h3>{esc(r["title"])}</h3>{t}<p>{esc(clip(item_desc(r), 170))}</p></div>'
            f'{f"<div class=ipic>{pic}</div>" if pic else ""}</div>'
            f'<div class="ifoot"><span>Đọc bài</span><span>Hỏi tư vấn miễn phí</span></div></a></article>')


# Tên thành phố tiếng Anh / chữ Hán -> tiếng Việt, để gõ "Đài Bắc", "Seoul"... đều tìm ra
CITY_ALIAS = {'Taipei': 'đài bắc', '臺北': 'đài bắc', '台北': 'đài bắc', 'New Taipei': 'tân bắc', '新北': 'tân bắc',
              'Taichung': 'đài trung', '臺中': 'đài trung', '台中': 'đài trung', 'Tainan': 'đài nam', '臺南': 'đài nam', '台南': 'đài nam',
              'Kaohsiung': 'cao hùng', '高雄': 'cao hùng', 'Taoyuan': 'đào viên', '桃園': 'đào viên', 'Hsinchu': 'tân trúc', '新竹': 'tân trúc',
              'Changhua': 'chương hóa', '彰化': 'chương hóa', 'Chiayi': 'gia nghĩa', '嘉義': 'gia nghĩa', 'Yunlin': 'vân lâm', '雲林': 'vân lâm',
              'Pingtung': 'bình đông', '屏東': 'bình đông', 'Hualien': 'hoa liên', '花蓮': 'hoa liên', 'Yilan': 'nghi lan', '宜蘭': 'nghi lan',
              'Keelung': 'cơ long', '基隆': 'cơ long', 'Miaoli': 'miêu lật', '苗栗': 'miêu lật', 'Taitung': 'đài đông', '臺東': 'đài đông',
              'Seoul': 'seoul xơ un', '서울': 'seoul', 'Busan': 'busan', '부산': 'busan', 'Daegu': 'daegu', '대구': 'daegu',
              'Incheon': 'incheon', '인천': 'incheon', 'Gwangju': 'gwangju', '광주': 'gwangju', 'Daejeon': 'daejeon', '대전': 'daejeon',
              'Ulsan': 'ulsan', 'Gyeonggi': 'gyeonggi', 'Suwon': 'suwon', 'Jeonju': 'jeonju', 'Cheongju': 'cheongju'}


def school_card(frm, s):
    sc = s['school']
    progs = [PROGRAMS[p] for p in sc['programs'] if PROGRAMS.get(p)]
    q = (s["name"] + " " + ("" if s["mixed"] else sc["english_name"]) + " " + sc["local_name"] + " " + sc["city"])
    q = (q + " " + " ".join(v for k, v in CITY_ALIAS.items() if k.lower() in q.lower())).lower()
    mk = 'kr' if sc['market'] == 'korea' else 'tw'
    sub = sc['local_name'] if sc['local_name'] and sc['local_name'] != s['name'] else ('' if s['mixed'] else sc['english_name'])
    intro = clip(sc['intro'], 150) if sc['intro'] else ''
    t = tags_html((MARKET.get(sc['market'], ''), mk), (sc['city'], ''), *[(x, 'p') for x in progs[:3]])
    return (f'<a class="sch" href="{href(frm, s["path"])}" data-m="{sc["market"]}" data-q="{esc(q)}">'
            f'<div class="shead"><i class="av {mk}"><svg><use href="#i-school"/></svg></i><span><b>{esc(s["name"])}</b>{f"<small>{esc(sub)}</small>" if sub else ""}</span><em aria-hidden="true">›</em></div>'
            f'{t}{f"<p class=sintro>{esc(intro)}</p>" if intro else ""}</a>')


def cover(frm, title, sub, tone, buttons, stats='', tabs='', avatar=None, banners=()):
    av = avatar or mark(frm)
    if banners:
        slides = ''.join(f'<div class="slide">{banner_img(frm, k, alt, eager=(i == 0))}</div>' for i, (k, alt) in enumerate(banners))
        dots = '' if len(banners) < 2 else '<div class="dots">' + ''.join(f'<i{" class=on" if i == 0 else ""}></i>' for i in range(len(banners))) + '</div>'
        top = f'<div class="cov photo"><div class="slides">{slides}</div>{dots}</div>'
    else:
        top = f'<div class="cov {tone}"></div>'
    return (f'<section class="profile{" hasphoto" if banners else ""}">{top}'
            f'<div class="pinfo"><div class="pav">{av}</div><div class="ptext"><h1>{esc(title)}</h1><p>{sub}</p>{stats}</div><div class="pbtn">{buttons}</div></div>'
            f'{f"<nav class=ptabs>{tabs}</nav>" if tabs else ""}</section>')


def cta_band(frm):
    return f'''<section class="ctabox"><div><h2>Bắt đầu bằng một buổi phân tích hồ sơ</h2><p>Gửi học lực, năm sinh và mong muốn. Chuyên viên gọi lại gợi ý hệ học, trường và chi phí phù hợp, miễn phí.</p></div>
<div class="ctabtn"><a class="btn" href="{SIGNUP}" rel="noopener">Đăng ký tư vấn</a><a class="btn gray" href="tel:{PHONE_TEL}">Gọi {PHONE}</a></div></section>'''


def list_page(path, title, intro, cards_html, crumbs, desc=None, extra=''):
    body = f'''<section class="head"><div><h1>{esc(title)}</h1>{f"<p class='lede'>{esc(intro)}</p>" if intro else ""}</div></section>
{extra}<section class="band tight"><div class="wrap grid">{cards_html or '<p class="empty">Chưa có bài viết.</p>'}</div></section>'''
    write(path, layout(path, title, desc or clip(intro or title), body, crumbs=crumbs))


def article_page(r, crumbs, label='', related=()):
    path = r['path']
    body_html = clean_body(r['body'])
    seen, picks = {path}, []
    for x in related:
        if x['path'] not in seen and len(picks) < 6:
            seen.add(x['path'])
            picks.append(x)
    rel = ''.join(card(path, x, label) for x in picks)
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': r['title'][:110],
           'datePublished': r['date'], 'dateModified': r['modified'], 'inLanguage': 'vi',
           'author': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'},
           'mainEntityOfPage': SITE + '/' + quote(path, safe='/-_.~'),
           **({'image': img_url(r['image'])} if r['image'] else {})}, ORG]
    hero = '' if PREVIEW or not r['image'] else f'<img class="cover" src="{esc(img_url(r["image"]))}" alt="{esc(r["title"])}">'
    body = f'''<article class="post band tight"><div class="wrap narrow">
<p class="kicker">{esc(label)}</p><h1>{esc(r["title"])}</h1>
<p class="meta">Cập nhật {vn_date(r["modified"])}</p>{hero}
<div class="prose"><!--noi-dung-->{body_html or '<p>Nội dung đang được cập nhật.</p>'}<!--/noi-dung--></div>
<aside class="ask"><b>Cần tư vấn trường hợp của bạn?</b><span>Mỗi hồ sơ khác nhau. Gọi <a href="tel:{PHONE_TEL}">{PHONE}</a> hoặc <a href="{SIGNUP}" rel="noopener">để lại số điện thoại</a>, chuyên viên sẽ gọi lại.</span></aside>
</div></article>
{f'<section class="band tight soft"><div class="wrap"><h2 class="sec">Bài liên quan</h2><div class="grid">{rel}</div></div></section>' if rel else ''}'''
    write(path, layout(path, r['seo_title'] or r['title'], item_desc(r), body, crumbs=crumbs, ld=ld, image=r['image'], kind='article'),
          lastmod=r['modified'], priority='0.7')


# ---------------- trang trường ----------------
for s in schools:
    sc = s['school']
    path = s['path']
    market_path = 'du-hoc-han-quoc/' if sc['market'] == 'korea' else 'du-hoc-dai-loan/'
    facts = [('Quốc gia', MARKET.get(sc['market'], '')), ('Thành phố', sc['city']), ('Khu vực', sc['region'] if not s['mixed'] else ''),
             ('Loại trường', sc['school_type'] if not s['mixed'] else ''),
             ('Tên tiếng Anh', sc['english_name'] if not s['mixed'] else ''), ('Tên bản địa', sc['local_name']),
             ('Hệ tuyển sinh', ', '.join(PROGRAMS.get(p, p) for p in sc['programs'] if PROGRAMS.get(p)))]
    facts_html = ''.join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k, v in facts if v)
    if sc['website'] and not s['mixed']:
        facts_html += f'<div><dt>Website</dt><dd><a href="{esc(sc["website"])}" rel="noopener" target="_blank">{esc(re.sub(r"^https?://(www\.)?", "", sc["website"]).rstrip("/"))}</a></dd></div>'
    intro_html = ''.join(f'<p>{esc(p)}</p>' for p in re.split(r'\n+', sc['intro']) if p.strip())
    merged = None if s.get('edited') else SCHOOL_POST.get(path)
    detail = clean_body(merged['body']) if merged else (intro_html if s['mixed'] else (clean_body(s['body']) or intro_html))
    if s['mixed'] and not merged:
        detail += '<p class="note">Thông tin chi tiết về hệ đào tạo, học phí và kỳ tuyển sinh của trường đang được cập nhật. Liên hệ để nhận thông tin mới nhất.</p>'
    open_bul = [b for b in bulletins if b['bulletin']['school_url'].rstrip('/').endswith(path.rstrip('/'))]
    bul_html = ''.join(f'<li><a href="{href(path, b["path"])}">{esc(b["title"])}</a></li>' for b in open_bul)
    same = [x for x in schools if x['school']['market'] == sc['market'] and x is not s and (not sc['city'] or x['school']['city'] == sc['city'])][:6]
    if len(same) < 6:
        same += [x for x in schools if x['school']['market'] == sc['market'] and x is not s and x not in same][:6 - len(same)]
    ld = [{'@context': 'https://schema.org', '@type': 'CollegeOrUniversity', 'name': s['name'],
           **({'alternateName': [n for n in [sc['english_name'] if not s['mixed'] else '', sc['local_name']] if n]} if (sc['local_name'] or (sc['english_name'] and not s['mixed'])) else {}),
           **({'sameAs': sc['website']} if sc['website'] and not s['mixed'] else {}),
           'address': {'@type': 'PostalAddress', **({'addressLocality': sc['city']} if sc['city'] else {}), 'addressCountry': 'KR' if sc['market'] == 'korea' else 'TW'},
           'url': SITE + '/' + quote(path, safe='/-_.~')}]
    banner = '' if PREVIEW or not sc['banner'] else f'<img class="cover" src="{esc(img_url(sc["banner"]))}" alt="{esc(s["name"])}">'
    body = f'''<section class="school band tight"><div class="wrap two">
<div>
 <p class="kicker">Trường {esc(MARKET.get(sc["market"], ""))}</p>
 <h1>{esc(s["name"])}</h1>{banner}
 <div class="prose"><!--noi-dung-->{detail}<!--/noi-dung--></div>
 {f'<h2 class="sec">Thông báo tuyển sinh</h2><ul class="links">{bul_html}</ul>' if bul_html else ''}
</div>
<aside class="side">
 <dl class="facts">{facts_html}</dl>
 <div class="ask col"><b>Muốn học trường này?</b><span>Chuyên viên kiểm tra hồ sơ và báo điều kiện, chi phí kỳ gần nhất.</span><a class="btn" href="{SIGNUP}" rel="noopener">Đăng ký tư vấn</a><a class="btn ghost" href="tel:{PHONE_TEL}">Gọi {PHONE}</a></div>
</aside>
</div></section>
<section class="band tight soft"><div class="wrap"><h2 class="sec">Trường khác ở {esc(sc["city"] or MARKET.get(sc["market"], ""))}</h2><div class="schools">{''.join(school_card(path, x) for x in same)}</div>
<p class="more"><a href="{href(path, 'tim-truong/')}">Xem tất cả {len(schools)} trường</a></p></div></section>'''
    write(path, layout(path, s['seo_title'] or f'{s["name"]}: điều kiện, hệ đào tạo, tuyển sinh', school_desc(s), body,
                       crumbs=[(market_path, 'Du học ' + MARKET.get(sc['market'], '')), ('tim-truong/', 'Trường học'), (path, s['name'])],
                       ld=ld, image=sc['banner'] or s['image']), lastmod=s['modified'], priority='0.7')


# ---------------- tìm trường ----------------
def school_finder(path, title, intro, market=None, crumbs=None):
    lst = [s for s in schools if not market or s['school']['market'] == market]
    lst.sort(key=lambda s: s['name'])
    tabs = '' if market else '<div class="tabs" role="group" aria-label="Quốc gia"><button type="button" data-f="" aria-pressed="true">Tất cả</button><button type="button" data-f="korea" aria-pressed="false">Hàn Quốc</button><button type="button" data-f="taiwan" aria-pressed="false">Đài Loan</button></div>'
    body = f'''<section class="head"><div><h1>{esc(title)}</h1><p class="lede">{esc(intro)}</p>
<div class="finder"><label class="search"><span>Tìm theo tên trường hoặc thành phố</span><input type="search" id="q" placeholder="Ví dụ: Kyungpook, Đài Trung, Ming Chuan" autocomplete="off"></label>{tabs}</div>
<p class="count" id="count" aria-live="polite">{len(lst)} trường</p></div></section>
<section class="band tight"><div class="wrap schools" id="list">{''.join(school_card(path, s) for s in lst)}</div><p class="wrap empty" id="none" hidden>Không thấy trường phù hợp. Thử từ khóa khác hoặc <a href="{SIGNUP}" rel="noopener">hỏi chuyên viên</a>.</p></section>
{cta_band(path)}'''
    write(path, layout(path, title, clip(intro), body, crumbs=crumbs), priority='0.8')


school_finder('tim-truong/', 'Tìm trường Hàn Quốc & Đài Loan',
              f'Danh bạ {len(schools)} trường đại học, cao đẳng tại Hàn Quốc và Đài Loan mà Du Học Hải Dương đang theo dõi. Gõ tên trường hoặc thành phố để lọc nhanh.',
              crumbs=[('tim-truong/', 'Tìm trường')])
school_finder('du-hoc-han-quoc/truong-dai-hoc-han-quoc/', 'Trường đại học Hàn Quốc',
              'Danh sách trường đại học, cao đẳng Hàn Quốc: thông tin trường, hệ học tiếng D-4, đại học D-2 và kỳ tuyển sinh.',
              'korea', [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('du-hoc-han-quoc/truong-dai-hoc-han-quoc/', 'Trường học')])
school_finder('du-hoc-dai-loan/truong-hoc/', 'Trường đại học Đài Loan',
              'Danh sách trường đại học, cao đẳng Đài Loan: hệ ngôn ngữ, 1+4, đại học, vừa học vừa làm và kỳ tuyển sinh.',
              'taiwan', [('du-hoc-dai-loan/', 'Du học Đài Loan'), ('du-hoc-dai-loan/truong-hoc/', 'Trường học')])

# ---------------- cẩm nang, bài viết, tin ----------------
for g in kr_guides:
    article_page(g, [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'Cẩm nang'), (g['path'], g['title'])],
                 'Cẩm nang du học Hàn Quốc', [x for x in kr_guides if set(x['topics']) & set(g['topics'])] + kr_guides)
for g in tw_guides:
    article_page(g, [('du-hoc-dai-loan/', 'Du học Đài Loan'), ('du-hoc-dai-loan/kinh-nghiem-du-hoc/', 'Kinh nghiệm'), (g['path'], g['title'])],
                 'Kinh nghiệm du học Đài Loan', [x for x in tw_guides if set(x['topics']) & set(g['topics'])] + tw_guides)

for p in posts:
    cat = next((CATS[c] for c in p['categories'] if c in CATS and c not in ('danh-muc-mac-dinh', 'khong-phan-loai')), None)
    crumbs = []
    if cat:
        chain, cur = [], cat
        while cur:
            chain.insert(0, cur)
            cur = CATS.get(cur['parent'])
        crumbs = [(c['path'], c['name'].title() if c['name'].isupper() else c['name']) for c in chain]
    rel = [x for x in posts if cat and cat['slug'] in x['categories']] + posts
    article_page(p, crumbs + [(p['path'], p['title'])], crumbs[-1][1] if crumbs else 'Thư viện', rel)

for n in news:
    article_page(n, [('tin-du-hoc/', 'Tin du học'), (n['path'], n['title'])], 'Tin du học', news)
for a in admissions:
    article_page(a, [('tuyen-sinh/', 'Tuyển sinh'), (a['path'], a['title'])], 'Chương trình tuyển sinh', admissions)

list_page('tin-du-hoc/', 'Tin du học', 'Thông báo học bổng, visa, kỳ thi và chính sách mới về du học Hàn Quốc, Đài Loan.',
          ''.join(card('tin-du-hoc/', n, 'Tin du học') for n in news), [('tin-du-hoc/', 'Tin du học')])
list_page('du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'Cẩm nang du học Hàn Quốc',
          'Kiến thức từ chọn trường, chọn hệ, visa D-2/D-4, TOPIK, chi phí đến cuộc sống và làm thêm tại Hàn Quốc.',
          ''.join(card('du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', g, 'Cẩm nang') for g in kr_guides),
          [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'Cẩm nang')])


# ---------------- tuyển sinh ----------------
rows = ''
for b in bulletins:
    bb = b['bulletin']
    st, cls = bul_status(b)
    rows += (f'<tr><td><a href="{href("tuyen-sinh/", b["path"])}">{esc(b["title"].capitalize() if b["title"].isupper() else b["title"])}</a></td><td>{esc(MARKET.get(bb["market"], ""))}</td>'
             f'<td>{esc(bb["program"])}</td><td>{esc(bb["intake"])}</td><td class="nw">{vn_date(bb["deadline"]) if bb["deadline"] else ""}</td><td><span class="tag {cls}">{st}</span></td></tr>')
    st_html = f'<span class="tag {cls}">{st}</span>'
    facts = [('Trường', bb['school_name']), ('Quốc gia', MARKET.get(bb['market'], '')), ('Hệ', bb['program']), ('Kỳ nhập học', bb['intake']),
             ('Bắt đầu nhận hồ sơ', vn_date(bb['start']) if bb['start'] else ''), ('Hạn nộp hồ sơ', vn_date(bb['deadline']) if bb['deadline'] else '')]
    school_link = ''
    if bb['school_url'] and '/truong-hoc/' in bb['school_url']:
        sp = 'truong-hoc/' + bb['school_url'].split('/truong-hoc/')[1].strip('/') + '/'
        if any(s['path'] == sp for s in schools):
            school_link = f'<p><a class="btn ghost" href="{href(b["path"], sp)}">Xem thông tin trường</a></p>'
    body = f'''<section class="band tight"><div class="wrap narrow"><p class="kicker">Thông báo tuyển sinh {st_html}</p><h1>{esc(b["title"])}</h1>
<dl class="facts wide">{''.join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k, v in facts if v)}</dl>
<div class="prose"><!--noi-dung-->{clean_body(b["body"]) or (f"<p>{esc(bb['note'])}</p>" if bb['note'] else '')}<!--/noi-dung--></div>{school_link}
<aside class="ask"><b>Muốn nộp hồ sơ kỳ này?</b><span>Gọi <a href="tel:{PHONE_TEL}">{PHONE}</a> hoặc <a href="{SIGNUP}" rel="noopener">đăng ký</a> để được kiểm tra điều kiện trước hạn nộp.</span></aside>
</div></section>'''
    write(b['path'], layout(b['path'], b['title'].capitalize() if b['title'].isupper() else b['title'],
                            clip(f"{bb['school_name']} tuyển sinh {bb['program']} kỳ {bb['intake']}. Hạn nộp hồ sơ {vn_date(bb['deadline'])}. Tư vấn miễn phí tại Du Học Hải Dương."),
                            body, crumbs=[('tuyen-sinh/', 'Tuyển sinh'), (b['path'], b['title'])], image=b['image']), lastmod=b['modified'])

adm_cards = ''.join(card('tuyen-sinh/', a, 'Chương trình') for a in admissions)
write('tuyen-sinh/', layout('tuyen-sinh/', 'Thông báo tuyển sinh du học Hàn Quốc, Đài Loan',
                           'Lịch tuyển sinh các trường Hàn Quốc và Đài Loan: hệ học, kỳ nhập học, hạn nộp hồ sơ và tình trạng nhận hồ sơ.',
                           f'''<section class="head"><div><h1>Thông báo tuyển sinh</h1><p class="lede">Các kỳ tuyển sinh Du Học Hải Dương đang theo dõi. Hạn nộp có thể thay đổi theo trường, hãy gọi để xác nhận trước khi chuẩn bị hồ sơ.</p></div></section>
<section class="band tight"><div class="wrap"><div class="scroll"><table class="stack"><thead><tr><th>Thông báo</th><th>Quốc gia</th><th>Hệ</th><th>Kỳ</th><th>Hạn nộp</th><th>Tình trạng</th></tr></thead><tbody>{rows}</tbody></table></div>
{f'<h2 class="sec">Chương trình chi tiết</h2><div class="grid">{adm_cards}</div>' if adm_cards else ''}</div></section>{cta_band('tuyen-sinh/')}''',
                           crumbs=[('tuyen-sinh/', 'Tuyển sinh')]), priority='0.8')

# ---------------- chuyên mục ----------------
posts_in = {}
for p in posts:
    for c in p['categories']:
        posts_in.setdefault(c, []).append(p)


def descendants(slug):
    out = {slug}
    for c in CATS.values():
        if c['parent'] in out:
            out |= descendants(c['slug'])
    return out


SPECIAL = {'du-hoc-dai-loan', 'du-hoc-han-quoc', 'truong-hoc', 'truong-dai-hoc-han-quoc', 'kinh-nghiem-du-hoc', 'cam-nang-du-hoc-han-quoc'}
for slug, c in CATS.items():
    if slug in SPECIAL or slug in ('khong-phan-loai',):
        continue
    lst = []
    for d in descendants(slug):
        lst += [p for p in posts_in.get(d, []) if p not in lst]
    if not lst:
        if c['parent'] == 'truong-hoc' or CATS.get(c['parent'], {}).get('parent') == 'truong-hoc':
            redirect(c['path'], 'du-hoc-dai-loan/truong-hoc/')
        continue
    lst.sort(key=lambda r: r['date'], reverse=True)
    chain, cur = [], c
    while cur:
        chain.insert(0, cur)
        cur = CATS.get(cur['parent'])
    name = c['name'].title() if c['name'].isupper() else c['name']
    list_page(c['path'], name, '', ''.join(card(c['path'], p, name) for p in lst),
              [(x['path'], x['name'].title() if x['name'].isupper() else x['name']) for x in chain],
              desc=clip(f'{name}: các bài viết mới nhất của Du Học Hải Dương. ' + ' · '.join(p['title'] for p in lst[:3])))

tw_posts = [p for p in posts if 'kinh-nghiem-du-hoc' in p['categories']]
list_page('du-hoc-dai-loan/kinh-nghiem-du-hoc/', 'Kinh nghiệm du học Đài Loan',
          'Hướng dẫn chọn hệ, apply trường, ARC, làm thêm, bảo hiểm, học bổng và cuộc sống tại Đài Loan.',
          ''.join(card('du-hoc-dai-loan/kinh-nghiem-du-hoc/', g, 'Kinh nghiệm') for g in tw_guides + tw_posts),
          [('du-hoc-dai-loan/', 'Du học Đài Loan'), ('du-hoc-dai-loan/kinh-nghiem-du-hoc/', 'Kinh nghiệm')])


# ---------------- trang thị trường ----------------
def market_hub(path, market, title, lede, points, guides, guide_hub, school_hub):
    lst = [s for s in schools if s['school']['market'] == market]
    feat = ([s for s in lst if s['school']['featured']] + [s for s in lst if s['school']['admissions_open'] and not s['mixed']] + lst)
    seen, top = set(), []
    for s in feat:
        if s['path'] not in seen:
            seen.add(s['path'])
            top.append(s)
    top = top[:9]
    cat_posts = []
    for d in descendants(path.strip('/')):
        cat_posts += [p for p in posts_in.get(d, []) if p not in cat_posts]
    cat_posts.sort(key=lambda r: r['date'], reverse=True)
    pts = ''.join(f'<li><b>{esc(a)}</b><span>{esc(b)}</span></li>' for a, b in points)
    body = cover(path, 'Du học ' + MARKET[market], esc(lede), 'kr' if market == 'korea' else 'tw',
                 f'<a class="btn" href="{SIGNUP}" rel="noopener">Kiểm tra hồ sơ</a><a class="btn gray" href="{href(path, school_hub)}">Xem {len(lst)} trường</a>',
                 stats=f'<p class="pstats"><b>{len(lst)}</b> trường · <b>{len(guides)}</b> bài cẩm nang</p>',
                 banners=[(market, 'Du học ' + MARKET[market] + ' cùng Du Học Hải Dương')]) + f'''
<section><h2 class="sec">Các hệ phổ biến</h2><ul class="points">{pts}</ul></section>
<section><div class="sechead"><h2>Trường tiêu biểu</h2><a href="{href(path, school_hub)}">Xem tất cả</a></div><div class="schools">{''.join(school_card(path, s) for s in top[:6])}</div></section>
<section><div class="sechead"><h2>Cẩm nang mới</h2><a href="{href(path, guide_hub)}">Xem tất cả</a></div><div class="grid">{''.join(card(path, g, 'Cẩm nang') for g in guides[:5])}</div></section>
{f'<section><h2 class="sec">Bài viết</h2><div class="grid">{"".join(card(path, p) for p in cat_posts[:5])}</div></section>' if cat_posts else ''}
{cta_band(path)}'''
    write(path, layout(path, title, clip(lede), body, crumbs=[(path, 'Du học ' + MARKET[market])], ld=[ORG]), priority='0.9')


market_hub('du-hoc-han-quoc/', 'korea', 'Du học Hàn Quốc: chọn đúng hệ, chọn đúng trường',
           'Lộ trình học tiếng D-4, đại học D-2 và chuyển chuyên ngành, được tư vấn theo học lực, tài chính và mục tiêu thật của từng học sinh.',
           [('Học tiếng (D-4-1)', 'Học tiếng Hàn tại trường đại học, sau đó xét lên chuyên ngành.'),
            ('Đại học, cao đẳng (D-2)', 'Vào thẳng chuyên ngành khi đủ điều kiện tiếng và học lực.'),
            ('Thạc sĩ', 'Dành cho người đã tốt nghiệp đại học, nhiều chương trình có học bổng.')],
           kr_guides, 'du-hoc-han-quoc/cam-nang-du-hoc-han-quoc/', 'du-hoc-han-quoc/truong-dai-hoc-han-quoc/')
market_hub('du-hoc-dai-loan/', 'taiwan', 'Du học Đài Loan: hệ ngôn ngữ, 1+4, đại học',
           'Học phí hợp lý, được làm thêm hợp pháp và nhiều học bổng. Du Học Hải Dương đồng hành từ chọn hệ, học tiếng đến khi nhập học.',
           [('Hệ ngôn ngữ', 'Học tiếng Trung tại trung tâm Hoa ngữ của trường đại học.'),
            ('Hệ 1+4', 'Một năm dự bị tiếng, bốn năm đại học.'),
            ('Đại học, vừa học vừa làm', 'Các chương trình chính quy và chương trình chuyên ban.'),
            ('Thạc sĩ, học bổng', 'Taiwan Scholarship, HES, INTENSE và học bổng của trường.')],
           tw_guides, 'du-hoc-dai-loan/kinh-nghiem-du-hoc/', 'du-hoc-dai-loan/truong-hoc/')

# ---------------- thư viện ----------------
all_reads = sorted(posts + kr_guides + tw_guides, key=lambda r: r['date'], reverse=True)


def is_korea(r):
    if r.get('market') in ('korea', 'taiwan'):
        return r['market'] == 'korea'
    if r['type'] == 'dhhd_kr_guide':
        return True
    if r['type'] == 'dhhd_tw_guide':
        return False
    return any('han-quoc' in c for c in r['categories']) or bool(re.search(r'hàn quốc|topik|seoul|busan', r['title'], re.I))


kr_reads = kr_guides + [r for r in posts if is_korea(r)]
tw_reads = tw_guides + [r for r in posts if not is_korea(r)]


def panel(pid, items, label, hidden):
    rows = ''.join(card('thu-vien/', r, label).replace('<article class="item"', f'<article class="item"{" data-more" if i >= 15 else ""}', 1) for i, r in enumerate(items))
    more = f'<button type="button" class="btn gray wide showmore">Xem thêm {len(items) - 15} bài</button>' if len(items) > 15 else ''
    return f'<div class="panel" id="p-{pid}"{" hidden" if hidden else ""}><div class="grid">{rows}</div>{more}</div>'


lib = f'''<section class="head"><div><h1>Cẩm nang du học</h1><p class="lede">Kiến thức chọn trường, hồ sơ, visa, chi phí, học bổng và cuộc sống du học, chia theo từng nước.</p>
<div class="seg" role="tablist" aria-label="Chọn nước">
<button type="button" role="tab" data-p="han-quoc" aria-selected="true">Hàn Quốc <small>{len(kr_reads)}</small></button>
<button type="button" role="tab" data-p="dai-loan" aria-selected="false">Đài Loan <small>{len(tw_reads)}</small></button></div></div></section>
<section>{panel('han-quoc', kr_reads, 'Hàn Quốc', False)}{panel('dai-loan', tw_reads, 'Đài Loan', True)}</section>'''
write('thu-vien/', layout('thu-vien/', 'Cẩm nang du học Hàn Quốc, Đài Loan',
                         'Cẩm nang du học Hàn Quốc và Đài Loan: chọn trường, hồ sơ, visa, chi phí, học bổng, cuộc sống và làm thêm.', lib,
                         crumbs=[('thu-vien/', 'Cẩm nang')]), priority='0.8')
for old in ('blogs/', 'thong-tin-du-hoc/'):
    redirect(old, 'thu-vien/')


def topic_hub(path, title, intro, words, crumbs):
    rx = re.compile('|'.join(words), re.I)
    lst = [r for r in all_reads if rx.search(r['title'])]
    list_page(path, title, intro, ''.join(card(path, r) for r in lst), crumbs)


topic_hub('ho-so-visa/', 'Hồ sơ & Visa du học', 'Checklist giấy tờ, visa D-2, D-4, ARC, thủ tục trước và sau khi bay.',
          ['hồ sơ', 'visa', 'arc', 'thủ tục', 'checklist', 'phỏng vấn', 'đăng ký người nước ngoài'], [('ho-so-visa/', 'Hồ sơ & Visa')])
topic_hub('hoc-bong-chi-phi/', 'Học bổng & Chi phí du học', 'Học phí, chi phí sinh hoạt, cách lập ngân sách và các loại học bổng Hàn Quốc, Đài Loan.',
          ['học bổng', 'chi phí', 'học phí', 'ngân sách', 'scholarship', 'tài chính', 'làm thêm'], [('hoc-bong-chi-phi/', 'Học bổng & Chi phí')])
topic_hub('dieu-kien-du-hoc-han-quoc/', 'Điều kiện du học Hàn Quốc', 'Điều kiện học lực, tiếng Hàn, tài chính và hồ sơ khi du học Hàn Quốc.',
          ['điều kiện', 'topik', 'hồ sơ', 'chọn trường', 'd-4', 'd-2', 'lộ trình'], [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('dieu-kien-du-hoc-han-quoc/', 'Điều kiện')])
topic_hub('chi-phi-du-hoc-han-quoc/', 'Chi phí du học Hàn Quốc', 'Học phí, chi phí sinh hoạt hằng tháng và cách lập ngân sách du học Hàn Quốc.',
          ['chi phí', 'học phí', 'ngân sách', 'ngân hàng', 'bảo hiểm'], [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('chi-phi-du-hoc-han-quoc/', 'Chi phí')])
topic_hub('hoc-bong-du-hoc-han-quoc/', 'Học bổng du học Hàn Quốc', 'Học bổng GKS, học bổng của trường và cách chuẩn bị.',
          ['học bổng', 'gks'], [('du-hoc-han-quoc/', 'Du học Hàn Quốc'), ('hoc-bong-du-hoc-han-quoc/', 'Học bổng')])
topic_hub('ho-so-len-chuyen-nganh/', 'Hồ sơ lên chuyên ngành', 'Chuẩn bị từ học tiếng lên chuyên ngành tại Hàn Quốc và Đài Loan.',
          ['chuyên ngành', 'lên đại học', 'từ học tiếng', 'từ trung tâm', 'topik', 'tocfl'], [('ho-so-len-chuyen-nganh/', 'Hồ sơ lên chuyên ngành')])

# ---------------- giới thiệu, liên hệ ----------------
proof_items = [p for p in by_type.get('dhhd_proof', []) if p['title']]
LEGAL_RX = re.compile(r'giấy chứng nhận|phòng cháy', re.I)
legal = [p for p in proof_items if LEGAL_RX.search(p['title'])]
stories = [p for p in proof_items if 'HÀNH TRÌNH' in p['title'].upper() and len(plain(p['body'])) > 300]
activities = [p for p in proof_items if p not in legal and p not in stories and len(p['title']) < 70
              and not re.search(r'visa|góc học viên|98%', p['title'], re.I) and not re.match(r'^\d+$', p['title'])]


def story_card(p):
    m = re.match(r'(.+?)\s+(HÀNH TRÌNH.*)$', p['title'])
    who, head = (m.group(1), m.group(2).capitalize()) if m else ('Học viên', p['title'])
    return f'<blockquote class="story"><p>{esc(clip(p["body"], 260))}</p><footer><b>{esc(who)}</b> · {esc(head)}</footer></blockquote>'


def act_card(p):
    pic = f'<img src="{esc(img_url(p["image"]))}" alt="{esc(p["title"])}" loading="lazy">' if p['image'] and not PREVIEW else f'<svg><use href="#i-check"/></svg>'
    return f'<li class="actrow"><i class="ath">{pic}</i><span><b>{esc(p["title"])}</b><small>{esc(clip(p["body"], 140))}</small></span></li>' 


VALUES = [('Tầm nhìn', 'Trở thành đơn vị tư vấn đáng tin cậy', 'Xây dựng hệ thống tư vấn du học Hàn Quốc và Đài Loan chuyên nghiệp, giúp học sinh lựa chọn con đường phù hợp và bền vững.'),
          ('Sứ mệnh', 'Vươn tầm thế hệ trẻ Việt', 'Tạo điều kiện để học sinh tiếp cận giáo dục quốc tế, nâng cao ngoại ngữ, kỹ năng và cơ hội nghề nghiệp sau tốt nghiệp.'),
          ('Giá trị cốt lõi', 'Trung thực, trách nhiệm, đồng hành', 'Không tư vấn quá khả năng hồ sơ, không hứa hẹn tuyệt đối và luôn công khai những điều học sinh cần chuẩn bị.')]
STEPS = [('Phân tích hồ sơ', 'Học lực, ngoại ngữ, tài chính và lịch sử học tập.'), ('Chọn lộ trình', 'Quốc gia, hệ học, trường và nguyện vọng dự phòng.'),
         ('Học tiếng', 'Đào tạo theo yêu cầu đầu vào và visa.'), ('Hoàn thiện hồ sơ', 'Dịch thuật, chứng thực, apply và phỏng vấn.'),
         ('Xin visa', 'Rà soát lần cuối và nộp đúng quy định.'), ('Nhập học', 'Vé máy bay, hành lý, đón sân bay và ký túc xá.')]
steps_html = '<ol class="steps">' + ''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in STEPS) + '</ol>'
values_html = '<div class="vals">' + ''.join(f'<div><small>{a}</small><b>{b}</b><p>{c}</p></div>' for a, b, c in VALUES) + '</div>'
def photo(rel, alt, cls=''):
    """Ảnh của web cũ: dùng bản đã lưu trong public/ nếu có, chưa có thì lấy từ web cũ."""
    if PREVIEW:
        return ''
    src = '/' + rel if (PUBLIC / rel).exists() else SITE + '/' + rel
    return f'<img{f" class={cls}" if cls else ""} src="{esc(src)}" alt="{esc(alt)}" loading="lazy">'


UP, PL = 'wp-content/uploads/2026/08/', 'wp-content/plugins/dhhd-company-profile/assets/images/'
LEGAL_IMG = {'doanh nghiệp': 'legal-business.webp', 'tư vấn du học': 'legal-consult.webp', 'phòng cháy': 'legal-pccc.webp'}
ACT_IMG = {'Team Building': 'activity-group.webp', 'Hướng dẫn': 'activity-guidance.webp', 'trải nghiệm': 'activity-game.webp',
           'chia sẻ': 'activity-sharing.webp', 'gia đình': 'activity-family.webp'}
SPACES = [('Góc học viên', 'DSC00934-scaled.jpg', ['DSC00714-scaled.jpg', 'DSC00780-scaled.jpg', 'DSC00782-scaled.jpg']),
          ('Đội ngũ làm việc tại văn phòng', 'DSC00724-scaled.jpg', ['DSC00755-scaled.jpg', 'DSC00714-scaled.jpg', 'DSC00679-scaled.jpg']),
          ('Khu vực sinh hoạt và ký túc xá học viên', 'DSC00890-scaled.jpg', ['DSC00885-scaled.jpg', 'DSC00838-scaled.jpg', 'DSC00815-scaled.jpg'])]
VISA = [('Hệ 1+4 và vừa học vừa làm', 'visa-cong-khai-da-che-13802-lv3Y9anG.jpg'), ('Visa D-4-1', 'visa-cong-khai-da-che-13800-5aCTqXhU.jpg'),
        ('Ngôn ngữ, tự túc, thạc sĩ', 'visa-cong-khai-da-che-13536-5dURcw3H.jpg')]
STORY_IMG = {'Ngọc': 'DSC00970-scaled.jpg', 'Thu Hương': 'DSC01999-scaled.jpg'}


def pick(m, title):
    return next((v for k, v in m.items() if k.lower() in title.lower()), '')


legal_html = ''.join(f'<figure class="cert">{photo(PL + pick(LEGAL_IMG, p["title"]), p["title"]) if pick(LEGAL_IMG, p["title"]) else ""}<figcaption>{esc(p["title"])}</figcaption></figure>' for p in legal)
spaces_html = ''.join(f'<div class="space"><div class="sp-main">{photo(UP + big, t)}</div><div class="sp-thumbs">{"".join(photo(UP + x, t) for x in th)}</div><b>{esc(t)}</b></div>' for t, big, th in SPACES)
visa_html = ''.join(f'<figure class="visa">{photo(UP + f, "Visa học viên: " + t)}<figcaption>{esc(t)}</figcaption></figure>' for t, f in VISA)
acts_html = ''.join(f'<figure class="actph">{photo(PL + pick(ACT_IMG, p["title"]), p["title"]) if pick(ACT_IMG, p["title"]) else ""}<figcaption><b>{esc(p["title"])}</b><span>{esc(clip(p["body"], 110))}</span></figcaption></figure>' for p in activities if pick(ACT_IMG, p['title']))


def story_full(p):
    m = re.match(r'(.+?)\s+(HÀNH TRÌNH.*)$', p['title'])
    who, head = (m.group(1), m.group(2).capitalize()) if m else ('Học viên', p['title'])
    img = photo(UP + pick(STORY_IMG, who), who) if pick(STORY_IMG, who) else ''
    return f'<article class="storyc">{f"<div class=st-img>{img}</div>" if img else ""}<div><b>{esc(who)}</b><small>{esc(head)}</small><p>{esc(clip(p["body"], 320))}</p></div></article>'


gt = f'''<section class="head"><div><h1>Giới thiệu Du Học Hải Dương</h1><p class="lede">Đồng hành bằng năng lực thật: giấy phép rõ ràng, quy trình minh bạch, hồ sơ học viên thực tế và trách nhiệm từ tư vấn đến nhập học.</p></div></section>
{f'<section class="gt-hero">{photo(UP + "DSC00724-scaled.jpg", "Đội ngũ Du học Hải Dương tại văn phòng")}</section>' if not PREVIEW else ''}
<section>{values_html}</section>
<section><h2 class="sec">Pháp lý và hồ sơ năng lực</h2><div class="certs">{legal_html}</div></section>
<section><h2 class="sec">Không gian học tập, làm việc và sinh hoạt</h2><div class="spaces">{spaces_html}</div></section>
<section><h2 class="sec">Góc visa học viên</h2><p class="lede">Visa thật của học viên, đã che thông tin cá nhân.</p><div class="visas">{visa_html}</div></section>
{f'<section><h2 class="sec">Phản hồi từ học viên</h2>{"".join(story_full(p) for p in stories)}</section>' if stories else ''}
{f'<section><h2 class="sec">Hoạt động học viên</h2><div class="acts-ph">{acts_html}</div></section>' if acts_html else ''}
<section><h2 class="sec">Quy trình 6 bước</h2>{steps_html}</section>
{cta_band('gioi-thieu/')}'''
write('gioi-thieu/', layout('gioi-thieu/', 'Giới thiệu Du Học Hải Dương', 'Du Học Hải Dương tư vấn du học Hàn Quốc và Đài Loan tại Hải Phòng: tầm nhìn, sứ mệnh, giá trị cốt lõi và quy trình 6 bước.', gt,
                            crumbs=[('gioi-thieu/', 'Giới thiệu')], ld=[ORG]), priority='0.6')
for old in ('gioi-thieu-du-hoc-hai-duong/',):
    redirect(old, 'gioi-thieu/')
for p in by_type.get('dhhd_proof', []) + by_type.get('dhhd_album', []):
    redirect(p['path'], 'gioi-thieu/')

contact = f'''<section class="head"><div><h1>Liên hệ Du Học Hải Dương</h1><p class="lede">Gọi, nhắn Zalo hoặc ghé văn phòng để được tư vấn lộ trình du học Hàn Quốc và Đài Loan.</p></div></section>
<section class="band tight"><div class="wrap contact">
<div class="cbox"><small>Điện thoại</small><a class="big" href="tel:{PHONE_TEL}">{PHONE}</a></div>
<div class="cbox"><small>Zalo</small><a class="big" href="{ZALO}" rel="noopener">0934 888 378</a></div>
<div class="cbox"><small>Email</small><a href="mailto:{EMAIL}">{EMAIL}</a></div>
<div class="cbox"><small>Văn phòng</small><span>{ADDRESS}</span><a href="{MAP}" rel="noopener">Mở bản đồ chỉ đường</a></div>
</div></section>{cta_band('lien-he/')}'''
write('lien-he/', layout('lien-he/', 'Liên hệ', f'Liên hệ Du Học Hải Dương: {ADDRESS}. Điện thoại {PHONE}. Tư vấn du học Hàn Quốc, Đài Loan miễn phí.', contact,
                         crumbs=[('lien-he/', 'Liên hệ')], ld=[ORG]), priority='0.6')
redirect('tu-van-du-hoc/', 'lien-he/')
redirect('bao-gia/', 'lien-he/')
redirect('trang-mau/', '')
for s in by_type.get('dhhd_source', []):
    redirect(s['path'], '')
for n in by_type.get('dhhd_news', []):
    if n not in news:
        redirect(n['path'], 'tin-du-hoc/')
for b in by_type.get('dhhd_bulletin', []):
    if b not in bulletins:
        redirect(b['path'], 'tuyen-sinh/')

# ---------------- trang chủ ----------------
FAQ = [('Hồ sơ của tôi phù hợp Hàn Quốc hay Đài Loan hơn?', 'Căn cứ vào điểm trung bình, năm tốt nghiệp, năng lực ngoại ngữ, tài chính, ngành muốn học và mục tiêu sau tốt nghiệp. Trung tâm kiểm tra hồ sơ trước khi đề xuất trường.'),
       ('Chi phí du học có được báo rõ từ đầu không?', 'Toàn bộ chi phí gồm học phí, ký túc xá, hồ sơ và vé máy bay được công khai trong hợp đồng cam kết, không phát sinh chi phí ẩn.'),
       ('Trung tâm có hỗ trợ học tiếng và phỏng vấn không?', 'Trung tâm có ký túc xá, lớp tiếng cấp tốc và luyện phỏng vấn 1:1 với giáo viên bản ngữ để học sinh tự tin khi xin visa.'),
       ('Khi sang trường, học sinh còn được hỗ trợ không?', 'Trung tâm có ban liên lạc tại Hàn Quốc và Đài Loan hỗ trợ đón sân bay, thủ tục nhập học, gia hạn visa và giới thiệu việc làm thêm hợp pháp.')]
faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in FAQ)
faq_ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}
open_rows = ''.join(
    f'<li><a href="{href("", b["path"])}"><b>{esc(b["bulletin"]["school_name"] or b["title"])}</b><span>{esc(b["bulletin"]["program"])} · kỳ {esc(b["bulletin"]["intake"])}</span><em class="tag {bul_status(b)[1]}">{bul_status(b)[0]}</em></a></li>'
    for b in bulletins[:5])
latest = sorted(kr_guides + tw_guides, key=lambda r: r['date'], reverse=True)[:6]
POST_AV = f'<i class="pav-sm">{mark("")}</i>'


def feed_post(frm, r, label, text):
    pic = f'<img src="{esc(img_url(r["image"]))}" alt="" loading="lazy">' if r.get('image') and not PREVIEW else ''
    art = pic or f'<svg aria-hidden="true"><use href="#i-{topic_icon(r["title"])}"/></svg>'
    return (f'<article class="fpost"><header>{POST_AV}<div><b>Du Học Hải Dương</b><small>{vn_date(r["modified"])} · {esc(label)}</small></div></header>'
            f'<p class="ptxt">{esc(text)}</p>'
            f'<a class="lp" href="{href(frm, r["path"])}"><div class="lpimg{" has" if pic else ""}" style="{grad(r["path"])}">{art}</div>'
            f'<div class="lptext"><small>duhochaiduong.vn</small><b>{esc(r["title"])}</b></div></a>'
            f'<footer><a href="{href(frm, r["path"])}"><svg><use href="#i-book"/></svg>Đọc bài</a><a href="{SIGNUP}" rel="noopener"><svg><use href="#i-chat"/></svg>Hỏi tư vấn</a></footer></article>')


feat = ([x for x in schools if not x['mixed'] and x['school']['programs']] + [x for x in schools if not x['mixed'] and x['school']['market'] == 'korea'])
seen_f, feat_u = set(), []
for x in feat:
    if x['path'] not in seen_f:
        seen_f.add(x['path'])
        feat_u.append(x)
feat = feat_u[:5]
intro_rows = [('i-info', 'Tư vấn du học <b>Hàn Quốc</b> và <b>Đài Loan</b>: chọn hệ, chọn trường, học tiếng, phỏng vấn, visa.'),
              ('i-pin', esc(ADDRESS)), ('i-check', 'Đã có giấy chứng nhận hoạt động tư vấn du học')]
intro_html = ''.join(f'<li><svg><use href="#{ic}"/></svg><span>{t}</span></li>' for ic, t in intro_rows)
ptabs = (f'<a href="{href("", "gioi-thieu/")}">Giới thiệu</a><a href="{href("", "tim-truong/")}">Trường học</a>'
         f'<a href="{href("", "tuyen-sinh/")}">Tuyển sinh</a><a href="{href("", "thu-vien/")}">Cẩm nang</a><a href="{href("", "lien-he/")}">Liên hệ</a>')
feed_items = sorted(kr_guides + tw_guides, key=lambda r: r['date'], reverse=True)[:6]
feed = ''.join(feed_post('', g, 'Cẩm nang Hàn Quốc' if g['type'] == 'dhhd_kr_guide' else 'Kinh nghiệm Đài Loan', clip(item_desc(g), 170)) for g in feed_items[:3])
feed2 = ''.join(feed_post('', g, 'Cẩm nang Hàn Quốc' if g['type'] == 'dhhd_kr_guide' else 'Kinh nghiệm Đài Loan', clip(item_desc(g), 170)) for g in feed_items[3:])
VIDEO = '' if PREVIEW else '<section class="video"><h2 class="sec">Video giới thiệu</h2><a class="yt" href="https://www.youtube.com/watch?v=CSy5PwK8xXE" data-yt="CSy5PwK8xXE" rel="noopener"><img src="https://i.ytimg.com/vi/CSy5PwK8xXE/hqdefault.jpg" alt="Video giới thiệu Du học Hải Dương" loading="lazy"><i aria-hidden="true"></i></a></section>'
home = cover('', 'Du Học Hải Dương', 'Tư vấn du học Hàn Quốc & Đài Loan · Định Hướng Tương Lai',
             'brand', f'<a class="btn" href="{SIGNUP}" rel="noopener">Đăng ký tư vấn</a><a class="btn gray" href="{ZALO}" rel="noopener"><svg><use href="#i-chat"/></svg>Nhắn Zalo</a><a class="btn gray" href="tel:{PHONE_TEL}"><svg><use href="#i-phone"/></svg>Gọi</a>',
             stats=f'<p class="pstats"><b>8+</b> năm kinh nghiệm · <b>3.000+</b> lượt tư vấn · <b>{len(schools)}</b> trường</p>',
             banners=[('taiwan', 'Du học Đài Loan cùng Du Học Hải Dương'), ('korea', 'Du học Hàn Quốc cùng Du Học Hải Dương')]) + f'''
<section class="intro"><h2>Giới thiệu</h2><p class="lead">Tư vấn theo năng lực thật, tài chính thật và mục tiêu thật. Theo sát hồ sơ từ chọn trường, học tiếng, phỏng vấn, xin visa đến khi nhập học.</p><ul class="irows">{intro_html}</ul><a class="btn gray wide" href="{href('', 'gioi-thieu/')}">Xem thêm về chúng tôi</a></section>
{VIDEO}
<section class="pick"><h2>Bạn muốn đi đâu?</h2><div class="two-mk">
<a class="mkc kr" href="{href('', 'du-hoc-han-quoc/')}"><b>Du học Hàn Quốc</b><span>D-4 học tiếng · D-2 đại học · Thạc sĩ</span><small>{sum(1 for x in schools if x['school']['market'] == 'korea')} trường</small></a>
<a class="mkc tw" href="{href('', 'du-hoc-dai-loan/')}"><b>Du học Đài Loan</b><span>Hệ ngôn ngữ · 1+4 · Đại học · Học bổng</span><small>{sum(1 for x in schools if x['school']['market'] == 'taiwan')} trường</small></a></div></section>
{feed}
<section><div class="sechead"><h2>Trường nổi bật</h2><a href="{href('', 'tim-truong/')}">Xem tất cả</a></div><div class="schools">{''.join(school_card('', x) for x in feat)}</div></section>
<section><h2 class="sec">Quy trình 6 bước</h2>{steps_html}</section>
{feed2}
<section><h2 class="sec">Câu hỏi thường gặp</h2><div class="faq">{faq_html}</div></section>'''
write('', layout('', 'Du Học Hải Dương: tư vấn du học Hàn Quốc, Đài Loan tại Hải Phòng',
                 'Du Học Hải Dương tư vấn du học Hàn Quốc và Đài Loan: chọn hệ, chọn trường, học tiếng, phỏng vấn, xin visa. Danh bạ trường, lịch tuyển sinh và cẩm nang cập nhật.',
                 home, ld=[ORG, faq_ld]), priority='1.0')

if PREVIEW:
    write('chua-co/', layout('chua-co/', 'Trang có trong bản chính thức', 'Bản xem thử',
          '<section class="head"><div><h1>Trang này có trong bản chính thức</h1><p class="lede">Bản xem thử chỉ gồm một số trang tiêu biểu. Bản chính thức có đủ hơn 500 trang: 273 trường, 158 bài viết, 46 cẩm nang, tin tức và tuyển sinh, giữ nguyên đường link cũ.</p>'
          f'<p><a class="btn" href="{href("chua-co/", "")}">Về trang chủ</a></p></div></section>', noindex=True))

for _hp in HIDDEN_POSTS:  # bài đã gỡ: chuyển về mục cẩm nang
    redirect(_hp, 'thu-vien/')

# ---------------- tìm kiếm chung: trường + cẩm nang + bài viết ----------------
def _idx(r, kind, market, desc, extra=''):
    return {'t': r.get('name') or r['title'], 'u': '/' + quote(r['path'], safe='/-_.~'), 'k': kind, 'm': market,
            'd': clip(desc, 130), 'x': extra}


search_index = []
for s in schools:
    sc = s['school']
    keys = (sc['english_name'] if not s['mixed'] else '') + ' ' + sc['local_name'] + ' ' + sc['city']
    keys += ' ' + ' '.join(v for k, v in CITY_ALIAS.items() if k.lower() in keys.lower())
    search_index.append(_idx(s, 'truong', sc['market'], sc['intro'] or '', keys))
for r in kr_reads:
    search_index.append(_idx(r, 'bai', 'korea', item_desc(r)))
for r in tw_reads:
    search_index.append(_idx(r, 'bai', 'taiwan', item_desc(r)))
(OUT / 'assets').mkdir(parents=True, exist_ok=True)
# Danh sách gọn cho phần mềm quản lý (mục "Bài đang có trên web"): không kèm nội dung,
# để máy chủ miễn phí đọc nhanh thay vì phải mở data.json 5 MB.
_ADMIN_TYPES = ('post', 'dhhd_kr_guide', 'dhhd_tw_guide', 'dhhd_news', 'dhhd_admission', 'dhhd_school')
admin_index = [{'path': i['path'], 'type': i['type'], 'title': (i.get('school') or {}).get('vi_name') or i['title'],
                'modified': i.get('modified', ''), 'market': (i.get('school') or {}).get('market') or i.get('market', '')}
               for i in ITEMS if i['type'] in _ADMIN_TYPES and not re.search(r'(^|-)thong-tin-|dieu-kien-nganh-hoc-hoc-phi', i['path'])]
(OUT / 'assets' / 'bai-viet.json').write_text(json.dumps(admin_index, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
(OUT / 'assets' / 'search.json').write_text(json.dumps(search_index, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

sk = f'''<section class="head"><div><h1>Tìm kiếm</h1><p class="lede">Tìm trường và bài cẩm nang du học Hàn Quốc, Đài Loan. Gõ có dấu hay không dấu đều được.</p>
<div class="finder"><label class="search"><span>Từ khóa</span><input type="search" id="sq" placeholder="Ví dụ: visa D-4, học bổng, Đài Trung, Kyungpook" autocomplete="off" autofocus></label></div>
<div class="tabs" role="group" aria-label="Loại kết quả"><button type="button" data-k="" aria-pressed="true">Tất cả</button><button type="button" data-k="truong" aria-pressed="false">Trường học</button><button type="button" data-k="bai" aria-pressed="false">Cẩm nang</button></div>
<p class="count" id="scount" aria-live="polite">Gõ từ khóa để tìm trong {len(schools)} trường và {len(kr_reads) + len(tw_reads)} bài viết.</p></div></section>
<section id="sres" data-src="{asset('tim-kiem/', 'assets/search.json')}"><div class="schools" id="sr-truong"></div><div class="grid" id="sr-bai"></div></section>
<section class="hint"><h2 class="sec">Gợi ý tìm nhanh</h2><p class="chips">{"".join(f'<a href="?q={quote(w)}">{esc(w)}</a>' for w in ['Visa D-4', 'Học bổng', 'Hệ 1+4', 'Chi phí', 'TOPIK', 'Làm thêm', 'Đài Bắc', 'Seoul'])}</p></section>'''
write('tim-kiem/', layout('tim-kiem/', 'Tìm kiếm trường và cẩm nang du học', 'Tìm trường đại học, cao đẳng và bài cẩm nang du học Hàn Quốc, Đài Loan tại Du Học Hải Dương.', sk,
                          crumbs=[('tim-kiem/', 'Tìm kiếm')], noindex=True), sitemap=False)

# ---------------- tệp phụ ----------------
if PUBLIC.exists():  # ảnh và tệp tĩnh khác (bản xem thử chỉ lấy logo, banner)
    if PREVIEW:
        shutil.copytree(PUBLIC / 'assets', OUT / 'assets', dirs_exist_ok=True)
    else:
        shutil.copytree(PUBLIC, OUT, dirs_exist_ok=True)
(OUT / 'assets').mkdir(parents=True, exist_ok=True)
for f in ('site.css', 'site.js'):
    shutil.copy(ROOT / 'static' / f, OUT / 'assets' / f)
(OUT / '404.html').write_text(layout('404/', 'Không tìm thấy trang', 'Trang bạn tìm không còn tồn tại.',
                                     f'<section class="head"><div><h1>Không tìm thấy trang</h1><p class="lede">Trang này đã được chuyển hoặc không còn. Bạn có thể <a href="/tim-truong/">tìm trường</a>, vào <a href="/thu-vien/">thư viện</a> hoặc gọi <a href="tel:{PHONE_TEL}">{PHONE}</a>.</p></div></section>',
                                     noindex=True).replace('../assets/', '/assets/'), encoding='utf-8')
if not PREVIEW:
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p, lm, pr in sorted(pages_written, key=lambda x: (-float(x[2]), x[0])):
        sm.append(f'<url><loc>{SITE}/{quote(p, safe="/-_.~")}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>')
    sm.append('</urlset>')
    (OUT / 'sitemap.xml').write_text('\n'.join(sm), encoding='utf-8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /wp-admin/\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf-8')
    # các sitemap cũ của WordPress trỏ về sitemap mới
    lines = [f'/{quote(o, safe="/-_.~")} /{quote(n, safe="/-_.~")} 301' for o, n in redirects]
    old_maps = ['wp-sitemap', 'sitemap_index', 'post-sitemap', 'page-sitemap', 'blocks-sitemap', 'dhhd_bulletin-sitemap', 'dhhd_kr_guide-sitemap',
                'dhhd_tw_guide-sitemap', 'dhhd_news-sitemap', 'dhhd_school-sitemap', 'category-sitemap', 'post_tag-sitemap',
                'dhhd_country-sitemap', 'dhhd_topic-sitemap', 'author-sitemap']
    lines += [f'/{m}.xml /sitemap.xml 301' for m in old_maps] + [
              '/feed/ /thu-vien/ 301', '/category/* /thu-vien/ 301', '/tag/* /thu-vien/ 301']
    (OUT / '_redirects').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (OUT / '_headers').write_text('/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n', encoding='utf-8')

report = {'pages': len(pages_written), 'redirects': len(redirects), 'schools': len(schools),
          'korea_schools_with_taiwan_content': [s['path'] for s in issues]}
(ROOT / 'content' / 'build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(OUT, 'trang:', len(pages_written), 'chuyển hướng:', len(redirects), 'trường lỗi nội dung:', len(issues))
