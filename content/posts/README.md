# Bài viết đăng từ phần mềm duhochaiduong.com

Mỗi bài là một tệp `<mã>.json`, do mục **Bài viết web** trong phần mềm tự ghi vào đây khi bấm "Đăng lên web".
Không cần sửa tay.

- `path` trùng một bài cũ: thay nội dung bài đó (sửa bài cũ).
- `path` mới: thêm bài mới.
- `"status": "hidden"`: gỡ bài khỏi web, link cũ chuyển về /thu-vien/.

Các trường: `path, kind (kr_guide | tw_guide | news | post), market (korea | taiwan), title, html, excerpt,
image, seoTitle, seoDesc, date, modified, source, status`.
Ảnh của bài nằm ở `public/uploads/web/<năm>/<tháng>/`.
