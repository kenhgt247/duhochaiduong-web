"""Chuyển file xuất WordPress (.xml) thành content/data.json cho web mới.

Chạy: python3 scripts/wp_import.py duong-dan/file.xml
Chỉ lấy nội dung đã đăng (publish). Bản nháp được bỏ qua.
"""
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlparse

NS = {
    'wp': 'http://wordpress.org/export/1.2/',
    'content': 'http://purl.org/rss/1.0/modules/content/',
    'excerpt': 'http://wordpress.org/export/1.2/excerpt/',
}
SITE = 'https://duhochaiduong.vn'
ROOT = Path(__file__).resolve().parent.parent


def t(el, path):
    return el.findtext(path, namespaces=NS) or ''


def meta(item):
    return {m.findtext('wp:meta_key', namespaces=NS): m.findtext('wp:meta_value', namespaces=NS) or ''
            for m in item.findall('wp:postmeta', NS)}


def path_of(link):
    """Đường dẫn của link cũ, dạng 'truong-hoc/dai-hoc-ajou/' (đã giải mã %xx)."""
    p = unquote(urlparse(link).path).strip('/')
    return (p + '/') if p else ''


def plain(s):
    s = re.sub(r'\[[^\]]*\]', ' ', s or '')
    s = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def unserialize_list(s):
    """Đọc mảng PHP đơn giản a:2:{i:0;s:3:"abc";...} thành list chuỗi."""
    return [v for v in re.findall(r's:\d+:"(.*?)";', s or '') if v]


def main(src):
    root = ET.parse(src).getroot().find('channel')
    items = root.findall('item')

    attachments = {t(i, 'wp:post_id'): t(i, 'wp:attachment_url') for i in items if t(i, 'wp:post_type') == 'attachment'}

    cats = {}
    for c in root.findall('wp:category', NS):
        cats[t(c, 'wp:category_nicename')] = {
            'slug': t(c, 'wp:category_nicename'),
            'name': html.unescape(t(c, 'wp:cat_name')),
            'parent': t(c, 'wp:category_parent'),
        }
    for c in cats.values():  # đường dẫn chuyên mục giống WordPress: cha/con/
        chain, cur = [], c
        while cur:
            chain.insert(0, cur['slug'])
            cur = cats.get(cur['parent'])
        c['path'] = '/'.join(chain) + '/'

    out = {'attachments': attachments, 'categories': cats, 'items': []}
    for it in items:
        if t(it, 'wp:status') != 'publish':
            continue
        kind = t(it, 'wp:post_type')
        if kind in ('attachment', 'nav_menu_item', 'custom_css', 'wp_global_styles', 'wpcf7_contact_form'):
            continue
        m = meta(it)
        terms = {}
        for c in it.findall('category'):
            terms.setdefault(c.get('domain'), []).append(c.get('nicename'))
        body = t(it, 'content:encoded')
        rec = {
            'id': t(it, 'wp:post_id'),
            'type': kind,
            'title': html.unescape(it.findtext('title') or '').strip(),
            'path': path_of(it.findtext('link') or ''),
            'date': t(it, 'wp:post_date')[:10],
            'modified': (t(it, 'wp:post_modified') or t(it, 'wp:post_date'))[:10],
            'body': body,
            'excerpt': plain(t(it, 'excerpt:encoded')),
            'seo_title': m.get('_yoast_wpseo_title', ''),
            'seo_desc': m.get('_yoast_wpseo_metadesc', ''),
            'image': attachments.get(m.get('_thumbnail_id', ''), ''),
            'categories': terms.get('category', []),
            'tags': terms.get('post_tag', []),
            'topics': terms.get('dhhd_kr_topic', []) + terms.get('dhhd_tw_topic', []) + terms.get('dhhd_topic', []),
        }
        if kind == 'dhhd_school':
            rec['school'] = {
                'market': m.get('_dhhd_sh_market', ''),
                'vi_name': m.get('_dhhd_sh_vi_name', ''),
                'local_name': m.get('_dhhd_sh_local_name', ''),
                'english_name': m.get('_dhhd_sh_english_name', ''),
                'city': m.get('_dhhd_sh_city', ''),
                'region': m.get('_dhhd_sh_region', ''),
                'school_type': m.get('_dhhd_sh_school_type', ''),
                'website': m.get('_dhhd_sh_website', ''),
                'intro': m.get('_dhhd_sh_intro', ''),
                'programs': unserialize_list(m.get('_dhhd_sh_programs', '')),
                'admissions_open': m.get('_dhhd_sh_admissions_open', '') == '1',
                'featured': m.get('_dhhd_sh_featured', '') == '1',
                'logo': attachments.get(m.get('_dhhd_sh_logo_id', ''), ''),
                'banner': attachments.get(m.get('_dhhd_sh_banner_id', ''), ''),
            }
        if kind == 'dhhd_bulletin':
            rec['bulletin'] = {
                'market': m.get('_dhhd_ab_market', ''),
                'intake': m.get('_dhhd_ab_intake', ''),
                'program': m.get('_dhhd_ab_program', ''),
                'start': m.get('_dhhd_ab_start_date', ''),
                'deadline': m.get('_dhhd_ab_deadline', ''),
                'school_name': m.get('_dhhd_ab_school_snapshot_name', '') or m.get('_dhhd_ab_manual_school_name', ''),
                'school_url': m.get('_dhhd_ab_school_snapshot_url', ''),
                'note': m.get('_dhhd_ab_note', ''),
            }
            rec['image'] = attachments.get(m.get('_dhhd_ab_image_id', ''), '') or rec['image']
        out['items'].append(rec)

    dest = ROOT / 'content' / 'data.json'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    counts = {}
    for r in out['items']:
        counts[r['type']] = counts.get(r['type'], 0) + 1
    print('Đã ghi', dest, counts)


if __name__ == '__main__':
    main(sys.argv[1])
