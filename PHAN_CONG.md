# Phân công công việc

## Thành viên

| Thành viên | Phụ trách chính |
| --- | --- |
| **Tài** | Cấu hình và kết nối các bước trong chương trình; tham gia phân tích và kiểm tra quy trình chạy. |
| **Như** | Chuẩn bị và nạp dữ liệu; làm biểu đồ, tổng hợp kết quả và cập nhật hướng dẫn sử dụng. |
| **Kiên** | Xác định câu hỏi và phạm vi phân tích; làm sạch dữ liệu, kiểm tra chất lượng và rà soát kết quả. |

Đây là phân công đầu mối cho từng phần việc. Cả nhóm cùng trao đổi, kiểm tra thay đổi của nhau và hỗ trợ hoàn thiện sản phẩm.

## Phạm vi dự án

Dự án kết hợp dữ liệu trận đấu LoL Esports từ Oracle’s Elixir với thông tin tướng từ Data Dragon. Nhóm thống kê tỷ lệ pick và ban theo lớp tướng, win rate theo lớp và vị trí, đồng thời so sánh cơ cấu pick giữa các giải đấu hoặc trận đấu với mức chung trong dữ liệu.

Kế hoạch ban đầu có đặt câu hỏi về ảnh hưởng của buff và nerf. Hiện dữ liệu chưa ghi lại các thay đổi này theo tướng và patch, nên nhóm chưa thể kiểm tra câu hỏi đó. Các kết quả pick, ban và win chỉ mô tả những gì có trong dữ liệu; chúng không đủ để khẳng định buff hay nerf là nguyên nhân làm thay đổi kết quả.

## Phân công theo giai đoạn

| Giai đoạn | Công việc | Phụ trách | Kết quả cần có |
| --- | --- | --- | --- |
| Khởi động | Tạo kho mã, thống nhất cấu trúc thư mục và cách dùng nhánh, commit, pull request | Tài | Kho mã có cấu trúc rõ ràng; cả nhóm thống nhất cách cộng tác |
| Khởi động | Chuẩn bị môi trường và đặt dữ liệu đầu vào đúng thư mục | Như | Có thể truy cập CSV trận đấu và dữ liệu Data Dragon theo hướng dẫn |
| Khởi động | Viết đề cương, câu hỏi phân tích, giả thuyết và giới hạn của dữ liệu | Kiên | Đề cương nêu rõ nhóm sẽ phân tích gì và chưa thể kết luận điều gì |
| Khởi động | Chuẩn bị khung xử lý lỗi, khảo sát dữ liệu và tạo dữ liệu mẫu nhỏ | Kiên phụ trách khung xử lý lỗi; cả nhóm cùng khảo sát và tạo dữ liệu mẫu | Có ghi chú về dữ liệu, khung xử lý lỗi thống nhất và dữ liệu mẫu dùng cho kiểm thử |
| Nạp dữ liệu | Viết cấu hình và phần đọc CSV trận đấu, JSON Data Dragon | Như | Chương trình đọc được dữ liệu từ các đường dẫn đã cấu hình |
| Nạp dữ liệu | Ghi từ điển dữ liệu; kiểm tra cột, kiểu dữ liệu và giá trị thiếu | Như | Có `tai_lieu/tu_dien_du_lieu.md` và kiểm thử cho dữ liệu hợp lệ, không hợp lệ |
| Làm sạch và ghép dữ liệu | Chuẩn hóa ngày giờ, patch và tên tướng; tách thông tin đội, người chơi; ghép lớp tướng | Kiên | Dữ liệu sau xử lý có cấu trúc thống nhất và ghép đúng thông tin tướng |
| Làm sạch và ghép dữ liệu | Kiểm tra cột thiếu, giá trị rỗng và các trường hợp dữ liệu đặc biệt | Kiên | Có kiểm thử cho các trường hợp chính và thống kê chất lượng dữ liệu sau xử lý |
| Phân tích | Tính tỷ lệ pick, ban và win rate theo lớp tướng, vị trí | Tài | Bảng kết quả ghi rõ số lượt và cách tính tỷ lệ |
| Phân tích | So sánh cơ cấu pick theo giải và theo trận với mức chung | Tài | Có bảng độ lệch và cách tính nhất quán |
| Phân tích | Kiểm tra cỡ mẫu, diễn giải kết quả và nêu giới hạn | Tài tổng hợp; cả nhóm cùng đối chiếu | Nhận xét dựa trên số liệu và không đưa ra kết luận về buff/nerf khi thiếu dữ liệu |
| Tích hợp chương trình | Kết nối các bước nạp, làm sạch, phân tích và vẽ biểu đồ; kiểm tra log và thông báo lỗi | Tài | Chạy được từng bước hoặc toàn bộ pipeline theo hướng dẫn |
| Biểu đồ | Vẽ biểu đồ pick, ban, win rate và độ lệch; rà lại nhãn và đơn vị | Như | Biểu đồ PNG dễ đọc và khớp với các bảng CSV |
| Báo cáo và tài liệu | Hoàn thiện README, từ điển dữ liệu và phần mô tả kết quả | Như tổng hợp; Tài và Kiên cùng rà soát | Hướng dẫn khớp với chương trình; số liệu trong báo cáo khớp tệp kết quả |
| Kiểm thử và review | Chạy kiểm thử, thử dữ liệu thiếu hoặc rỗng, góp ý thay đổi mã | Cả ba thành viên | Kiểm thử đạt và thay đổi được review trước khi nhập vào nhánh chính |
| Trình bày | Làm slide, đối chiếu số liệu và chuẩn bị phần trình bày | Cả ba thành viên | Slide thống nhất với báo cáo; mỗi người nắm rõ phần mình trình bày |
| Bàn giao | Chạy lại quy trình, kiểm tra tệp cần nộp và đóng gói sản phẩm | Cả ba thành viên | Nhóm có thể tạo lại kết quả theo hướng dẫn và bàn giao đủ mã, tài liệu |

## Cách phối hợp

- Người phụ trách chính theo dõi tiến độ phần việc và cập nhật mã hoặc tài liệu liên quan. Các thành viên có thể hỗ trợ nhau khi cần.
- Mỗi người làm thay đổi trên nhánh riêng và gửi pull request để nhập vào nhánh chính. Pull request cần ghi ngắn gọn nội dung thay đổi và cách kiểm tra.
- Thành viên khác xem lại thay đổi trước khi gộp. Người gửi pull request giải thích và xử lý góp ý.
- Khi sửa cách tính, cấu trúc dữ liệu hoặc bảng kết quả, nhóm cập nhật tài liệu liên quan để người khác có thể hiểu và chạy lại quy trình.
- Chỉ đưa dữ liệu, môi trường ảo, cache và kết quả sinh tự động vào kho mã khi dự án thực sự cần các tệp đó.

## Theo dõi tiến độ

Thời hạn, trạng thái và liên kết pull request được cập nhật trong bảng kế hoạch của nhóm. Tệp này ghi người phụ trách và kết quả cần đạt cho từng phần việc.
