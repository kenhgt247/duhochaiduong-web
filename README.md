# duhochaiduong-web

Web mới của Du Học Hải Dương (duhochaiduong.vn), thay cho WordPress. Web tĩnh, tải nhanh, chuẩn SEO, giữ nguyên mọi đường link cũ.

## Cấu trúc

- `content/data.json`: toàn bộ nội dung lấy từ WordPress (trường, bài viết, cẩm nang, tuyển sinh, trang).
- `scripts/build.py`: dựng web vào thư mục `dist/`.
- `scripts/wp_import.py`: đọc lại file xuất WordPress (.xml) thành `content/data.json`.
- `scripts/fetch_images.py`: tải ảnh từ web cũ về `public/wp-content/uploads/` (giữ đường dẫn cũ).
- `static/`: giao diện (CSS, JS).
- `public/`: ảnh và tệp tĩnh, được chép nguyên vào web.

## Dựng web

```
python3 scripts/build.py           # bản chính thức -> dist/
python3 scripts/build.py --preview # bản xem thử -> preview/
```

Chỉ cần Python 3, không cần cài thêm gì.

## Đưa lên Cloudflare Pages

Workers & Pages → Create → Pages → Connect to Git → chọn repo này:

- Build command: `python3 scripts/build.py`
- Build output directory: `dist`

Tệp `_redirects` (chuyển hướng 301 link cũ) và `_headers` được tạo tự động trong `dist/`.

## Thứ tự chuyển từ WordPress

1. Chạy tác vụ "Tải ảnh từ web cũ" (tab Actions) để lưu ảnh vào repo **trước khi** tắt WordPress.
2. Kiểm tra web trên địa chỉ `*.pages.dev`.
3. Trỏ tên miền duhochaiduong.vn sang Cloudflare Pages.
4. Gửi `https://duhochaiduong.vn/sitemap.xml` trong Google Search Console.
