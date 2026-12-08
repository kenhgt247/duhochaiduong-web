"""Tải toàn bộ ảnh của web WordPress cũ về thư mục public/wp-content/uploads/.

Giữ nguyên đường dẫn cũ để link ảnh và thứ hạng ảnh trên Google không đổi.
Ảnh đã có thì bỏ qua, nên chạy lại bao nhiêu lần cũng được.
Chạy: python3 scripts/fetch_images.py
"""
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
RX = re.compile(r'https?://duhochaiduong\.vn/wp-content/uploads/[^\s"\'<>)\]]+', re.I)


def urls():
    data = json.loads((ROOT / 'content' / 'data.json').read_text(encoding='utf-8'))
    found = set(u for u in data['attachments'].values() if u)
    for it in data['items']:
        found.update(RX.findall(it.get('body') or ''))
        for k in ('image',):
            if it.get(k):
                found.add(it[k])
        sc = it.get('school') or {}
        for k in ('logo', 'banner'):
            if sc.get(k):
                found.add(sc[k])
    # Ảnh nằm trong plugin "Hồ sơ năng lực" (không thuộc thư viện ảnh nên bản xuất không có)
    plugin = 'https://duhochaiduong.vn/wp-content/plugins/dhhd-company-profile/assets/images/'
    for n in ('hero-office', 'hero-team', 'story-director', 'legal-business', 'legal-consult', 'legal-pccc', 'fallback-visa',
              'fallback-feedback', 'activity-group', 'activity-guidance', 'activity-game', 'activity-sharing', 'activity-family'):
        found.add(plugin + n + '.webp')
    return sorted(u for u in found if '/wp-content/uploads/' in u or '/wp-content/plugins/' in u)


def fetch(u):
    path = unquote(urlparse(u).path)
    dest = PUBLIC / path.lstrip('/')
    if dest.exists() and dest.stat().st_size > 0:
        return 'skip'
    dest.parent.mkdir(parents=True, exist_ok=True)
    safe = 'https://duhochaiduong.vn' + quote(path)
    for attempt in range(3):
        try:
            req = urllib.request.Request(safe, headers={'User-Agent': 'Mozilla/5.0 (DuHocHaiDuong migration)'})
            with urllib.request.urlopen(req, timeout=40) as r:
                dest.write_bytes(r.read())
            return 'ok'
        except Exception as e:  # thử lại 3 lần rồi ghi nhận lỗi
            err = e
            time.sleep(2 * (attempt + 1))
    return f'fail {u} {err}'


def main():
    lst = urls()
    print('Tổng số ảnh:', len(lst))
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(fetch, lst))
    fails = [r for r in res if r.startswith('fail')]
    print('Mới tải:', res.count('ok'), '· Đã có:', res.count('skip'), '· Lỗi:', len(fails))
    for f in fails[:50]:
        print(f)
    (ROOT / 'content' / 'image-fetch-report.txt').write_text('\n'.join(fails) + '\n', encoding='utf-8')
    if len(fails) > len(lst) * 0.5:
        sys.exit('Quá nửa số ảnh tải lỗi: web cũ có thể đang chặn hoặc đã tắt.')


if __name__ == '__main__':
    main()
