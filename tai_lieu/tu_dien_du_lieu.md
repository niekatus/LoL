# Từ điển dữ liệu

## 1. Nguồn 1: Dữ liệu có được từ các trận đấu (`data/raw/*.csv`)

Tệp gốc `2026_LoL_esports_match_data_from_OraclesElixir.csv` gồm **118.284 dòng** (9.857 trận đấu, mỗi trận 12 dòng: 10 dòng tuyển thủ (tức là 2 đội, mỗi đội có 5 người) và 2 dòng `team`) và **165 cột**.

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị/ Ví dụ | Mô tả |
| --- | --- | --- | --- | --- |
| `gameid` | Chuỗi | Không | `'13057-13057_game_1'`, `'LOLTMNT05_171038'` | Mỗi trận đều có một ID khác nhau, dùng cái này để đếm số trận đấu trong file |
| `datacompleteness` | Chuỗi | Không | `{'complete', 'partial'}` | Nếu `complete` thì dòng đó có đầy đủ dữ liệu của trận; còn `partial` là vẫn còn thiếu một vài chỉ số nào đó |
| `league` | Chuỗi | Không | `'LCK'`, `'LPL'`, `'LEC'`, `'LCS'`, `'MSI'`, `'WLDs'`, ... | Mã viết tắt tên của các giải đấu khác nhau trong năm |
| `year` | Số nguyên | Năm | `{2025, 2026, 2027}` | Năm mà giải đấu được tổ chức (mặc dù toàn bộ giải đấu trong file là diễn ra năm 2026 nhưng vẫn có những dòng ghi year là 2027, tức là giải đấu đó trên danh nghĩa là của năm 2027 chứ thực tế là diễn ra trong năm 2026) |
| `split` | Chuỗi | Không | `'Spring'`, `'Summer'`, `'Split 1'`, ..., hoặc thiếu (`NaN`) | Mùa (season) của giải đấu, một giải đấu có thể diễn ra trong nhiều mùa, tùy giải có cách đặt tên mùa khác nhau |
| `playoffs` | Số nguyên | Không | `{0, 1}` | Đánh dấu trận vòng loại trực tiếp (`1`) hay vòng bảng (`0`) |
| `date` | Ngày giờ (sau làm sạch thì toàn bộ là `datetime64`) | Thời điểm (UTC) | `2026-01-01 09:14:49` đến `2026-11-01 11:42:53` | Thời điểm diễn ra trận đấu trên thực tế |
| `game` | Số nguyên | Ván | `>= 1` | Thứ tự ván đấu trong loạt trận |
| `patch` | Chuỗi | Không | `'15.24'`, `'16.01'` .. `'16.20'` | Phiên bản của trò chơi mà diễn ra trận đấu đó (dùng cái này để ghép với patch trong data dragon) (lưu ý `16.01` và `16.10` là hai bản khác nhau) |
| `participantid` | Số nguyên | Không | `{1..10, 100, 200}` | Mã vị trí tham gia trong trận (`1..10`: tuyển thủ; `100/200`: đội) |
| `side` | Chuỗi | Không | `{'Blue', 'Red'}` | Phe trên bản đồ (Đội Xanh / Đội Đỏ) |
| `position` | Chuỗi | Không | `{'top', 'jng', 'mid', 'bot', 'sup', 'team'}` | Vị trí thi đấu sau chuẩn hoá (`team` là dòng tổng hợp cả đội) |
| `playername` | Chuỗi | Không | Tên tuyển thủ hoặc `NaN` ở dòng `team` | Tên thi đấu của tuyển thủ |
| `teamname` | Chuỗi | Không | Tên đội tuyển | Tên đội tuyển tham gia trận |
| `champion` | Chuỗi | Không | `'Aatrox'`, `'Kai\'Sa'`, `'Wukong'`, ..., hoặc `NaN` ở dòng `team` | Tên tướng được tuyển thủ chọn |
| `ban1` .. `ban5` | Chuỗi | Không | Tên tướng bị cấm hoặc `NaN` (khi không cấm / thiếu dữ liệu) | 5 lượt cấm của mỗi đội; pipeline lấy từ các dòng `position == 'team'` |
| `pick1` .. `pick5` | Chuỗi | Không | Tên tướng theo thứ tự chọn trên dòng `team` (`NaN` ở dòng tuyển thủ) | Thứ tự chọn tướng của đội |
| `gamelength` | Số nguyên | Giây (`s`) | `877` – `3657` (trong dữ liệu 2026) | Thời lượng trận đấu |
| `result` | Số nguyên (`Int64` sau làm sạch) | Không | `{0, 1}` (`0`: thua, `1`: thắng; ngoài tập thành `pd.NA`) | Kết quả thắng/thua của tuyển thủ hoặc đội |
| Nhóm chỉ số trận đấu khác | Số thực / Số nguyên | Vàng, sát thương, điểm, số lượng | Vàng, sát thương, điểm, số lượng (`kills`, `deaths`, `assists`, `totalgold`, `dpm`, `goldat10..25`, ...) | Các chỉ số giao tranh, kinh tế và diễn biến theo mốc phút 10/15/20/25 |

## 2. Nguồn 2: Thông số tướng Data Dragon (`data/external/datadragon/champion/*.json`)

Gồm **20 tệp JSON** theo từng phiên bản từ `15.24.1` đến `16.20.1` tương ứng với các patch xuất hiện trong tập trận đấu.

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị/ Ví dụ | Mô tả |
| --- | --- | --- | --- | --- |
| `id` (`champion_id` sau ghép) | Chuỗi | Không | `'Aatrox'`, `'Kaisa'`, `'MonkeyKing'` | Mã định danh của con tướng, mỗi tướng có một ID khác nhau, qua các bản vá thì id của tướng không thay đổi |
| `key` | Chuỗi | Không | `'266'`, `'103'` | Mã số định danh của tướng |
| `name` | Chuỗi | Không | `'Aatrox'`, `'Kai\'Sa'`, `'Wukong'` | Tên của tướng |
| `version` | Chuỗi | Không | `'15.24.1'` .. `'16.20.1'` | Phiên bản của trò chơi |
| `patch` | Chuỗi | Không | `'15.24'`, `'16.1'` .. `'16.20'` | Phiên bản chuẩn hoá `major.minor` dùng làm khoá ghép |
| `tags` | Chuỗi | Không | `'Mage \| Assassin'`, `'Fighter'` | Danh sách các lớp tướng |
| `tag_1` | Chuỗi | Không | `{'Assassin', 'Fighter', 'Mage', 'Marksman', 'Support', 'Tank'}` | Lớp tướng chính (con tướng nào cũng có tag_1) |
| `tag_2` | Chuỗi | Không | Cùng tập 6 lớp hoặc `NaN` | Lớp tướng phụ (chỉ có một số tướng thuộc vào cả 2 lớp tướng khác nhau, ví dụ như vừa là Đấu sĩ, vừa là Đỡ đòn) |
| `attack`, `defense`, `magic`, `difficulty` | Số nguyên | Điểm đánh giá | `0` – `10` | Chỉ số đặc trưng cơ bản của tướng trong Data Dragon |

## 3. Dữ liệu sau hợp nhất và làm sạch (`data/processed/du_lieu_sach.csv`)

- Hợp nhất trái (`left join`) bảng trận đấu với bảng tra cứu tướng Data Dragon theo khoá `(champion, patch)` (có bước chuẩn hoá tên/id tướng và dự phòng theo tên tướng khi khác patch).
- Làm sạch giữ các trận `datacompleteness == 'complete'`, chuẩn hoá chuỗi, chuẩn hoá `position`, ép kiểu `date` (`datetime64`) và `result` (`Int64`), và loại bỏ bản ghi trùng theo `(gameid, side, position)`.
- Bổ sung 4 cột từ Data Dragon: `champion_id`, `tags`, `tag_1`, `tag_2`. Các dòng `position == 'team'` có `champion` và 4 cột lớp tướng mang giá trị `NaN`.

## 4. Các bảng kết quả phân tích (`ket_qua/bang/b1` – `b4`)

### b
| Tên cột | Bảng sử dụng | Kiểu dữ liệu | Đơn vị | Miền giá trị | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `champion_class` | `b1`, `b2` | Chuỗi | Không | 6 lớp tướng Data Dragon | Tên lớp tướng (tướng có 2 lớp được tính vào cả hai) |
| `so_luot_chon` | `b1`, `b3`, `b4` | Số nguyên | Lượt chọn | `>= 0` | Tổng số lượt chọn (trong lớp, giải đấu hoặc 1 trận) |
| `ty_le_chon` | `b1` | Số thực | Phần trăm (`%`) | `[0, 100]` (tổng 6 lớp > 100%) | Tỷ lệ lượt chọn chứa lớp tướng trên tổng số lượt chọn hợp lệ |
| `so_luot_cam` | `b1` | Số nguyên | Lượt cấm | `>= 0` | Tổng số lượt cấm tướng thuộc lớp |
| `ty_le_cam` | `b1` | Số thực | Phần trăm (`%`) | `[0, 100]` (tổng 6 lớp > 100%) | Tỷ lệ lượt cấm chứa lớp tướng trên tổng số lượt cấm hợp lệ |
| `position` | `b2` | Chuỗi | Không | `{'top', 'jng', 'mid', 'bot', 'sup'}` | Vị trí thi đấu của tuyển thủ |
| `so_van` | `b2`, `b3` | Số nguyên | Ván đấu | `>= 1` | Số lượt chọn / số ván duy nhất của nhóm |
| `so_tran_thang` | `b2` | Số nguyên | Ván thắng | `0 <= so_tran_thang <= so_van` | Số lượt chọn thuộc đội thắng (`result == 1`) |
| `ty_le_thang` | `b2` | Số thực | Phần trăm (`%`) | `[0, 100]` | Tỷ lệ thắng (`so_tran_thang / so_van * 100`) |
| `dat_nguong` | `b2`, `b3` | Boolean | Không | `{True, False}` | Đánh dấu nhóm đạt ngưỡng cỡ mẫu tối thiểu (`100` ở `b2`, `50` ở `b3`) |
| `league` | `b3`, `b4` | Chuỗi | Không | Mã giải đấu | Tên giải đấu của nhóm hoặc của trận đấu |
| `do_lech_phan_bo` | `b3`, `b4` | Số thực | Không (TVD) | `[0, 1]` | Total Variation Distance `0.5 * sum(\|p_nhom - p_chung\|)` so với phân bố lớp toàn mùa |
| `do_lech_diem_phan_tram` | `b4` | Số thực | Điểm phần trăm | `[0, 100]` | Độ lệch tuyệt đối trung bình của tỷ lệ chọn 6 lớp trong trận so với trung bình toàn mùa |

## 5. Bảng phân tích biến động quanh sự kiện patch (`b5` và `b6`)

- `ket_qua/bang/b5_anh_huong_buff_nerf.csv` (**816 dòng** = 272 sự kiện × 3 chỉ số, hoặc 828 dòng = 276 sự kiện × 3 chỉ số khi chạy dự phòng Data Dragon): lưu kết quả so sánh `win_rate`, `pick_rate` và `ban_rate` của từng tướng giữa cửa sổ 1 patch trước và 1 patch sau sự kiện `buff`/`nerf`/`adjustment`.
- `ket_qua/bang/b6_doi_chung_khong_doi.csv` (**8.577 dòng** = 2.859 cặp tướng–patch không đổi × 3 chỉ số): có cấu trúc cột giống hệt `b5`, lưu nhóm đối chứng `event_type == 'unchanged'` gồm các tướng không có sự kiện thay đổi tại cùng bản patch.

| Tên cột | Bảng sử dụng | Kiểu dữ liệu | Đơn vị | Miền giá trị | Mô tả |
| --- | --- | --- | --- | --- | --- |
| `champion_name` | `b5`, `b6` | Chuỗi | Không | Tên tướng chuẩn Data Dragon (`'Ahri'`, `'Kai\'Sa'`, ...) | Tên tướng được theo dõi biến động qua bản patch |
| `event_patch` | `b5`, `b6` | Chuỗi | Không | `'16.2'` .. `'16.20'` | Phiên bản áp dụng sự kiện (đã chuẩn hoá `major.minor`) |
| `event_type` | `b5`, `b6` | Chuỗi | Không | `{'buff', 'nerf', 'adjustment'}` ở `b5`; `'unchanged'` ở `b6` | Loại sự kiện cân bằng của tướng tại `event_patch` |
| `metric` | `b5`, `b6` | Chuỗi | Không | `{'win_rate', 'pick_rate', 'ban_rate'}` | Chỉ số được so sánh trước và sau patch |
| `denominator_mode` | `b5`, `b6` | Chuỗi | Không | `{'games', 'slots'}` | Chế độ mẫu số cho `pick_rate`/`ban_rate` (mặc định `games`: tính trên tổng số trận) |
| `patches_before`, `patches_after` | `b5`, `b6` | Chuỗi | Không | Ví dụ `'16.1'`, `'16.2'` (hoặc trống nếu thiếu cửa sổ) | Các bản patch nằm trong cửa sổ trước và sau sự kiện |
| `games_before`, `games_after` | `b5`, `b6` | Số nguyên | Trận đấu | `>= 0` (hoặc trống nếu thiếu cửa sổ) | Số trận dùng để kiểm tra ngưỡng `min_games = 20` trong từng cửa sổ |
| `champ_games_before`, `champ_games_after` | `b5`, `b6` | Số nguyên | Trận đấu | `>= 0` | Số trận duy nhất có sự xuất hiện (chọn hoặc cấm) của tướng trong từng cửa sổ |
| `total_games_before`, `total_games_after` | `b5`, `b6` | Số nguyên | Trận đấu | `>= 0` | Tổng số trận đấu của toàn bộ giải trong cửa sổ trước và sau |
| `rate_before`, `rate_after` | `b5`, `b6` | Số thực | Phần trăm (`%`) | `[0, 100]` | Giá trị gộp (pooled rate) của chỉ số ở cửa sổ trước và sau sự kiện |
| `delta_percentage_points` | `b5`, `b6` | Số thực | Điểm phần trăm | `[-100, 100]` | Mức biến động `rate_after - rate_before` |
| `status` | `b5`, `b6` | Chuỗi | Không | `{'ok', 'below_min_games', 'metric_without_data', 'insufficient_patch_window', 'event_patch_not_in_matches'}` | Trạng thái hợp lệ của phép so sánh (chỉ các dòng `ok` được đưa vào tổng hợp) |
