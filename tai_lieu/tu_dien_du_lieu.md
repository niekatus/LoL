# Từ điển dữ liệu

Tài liệu này mô tả các cột chính từ hai nguồn dữ liệu đầu vào (`data/raw/` và `data/external/`), bảng dữ liệu sau hợp nhất và làm sạch (`data/processed/du_lieu_sach.csv`), cùng các bảng kết quả tổng hợp (`ket_qua/bang/`).

## 1. Nguồn 1: Lịch sử trận đấu Oracle's Elixir (`data/raw/*.csv`)

Tệp gốc `2026_LoL_esports_match_data_from_OraclesElixir.csv` gồm **118.284 dòng** (9.857 trận đấu, mỗi trận 12 dòng: 10 dòng tuyển thủ và 2 dòng `team`) và **165 cột**.

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị / Ví dụ | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `gameid` | Chuỗi | Không | `'13057-13057_game_1'`, `'LOLTMNT05_171038'` | Mã định danh duy nhất của từng trận đấu |
| `datacompleteness` | Chuỗi | Không | `{'complete', 'partial'}` | Mức độ đầy đủ dữ liệu của trận đấu (`complete`: đủ toàn bộ chỉ số; `partial`: thiếu chỉ số timeline) |
| `league` | Chuỗi | Không | `'LCK'`, `'LPL'`, `'LEC'`, `'LCS'`, `'MSI'`, `'WLDs'`, ... | Mã viết tắt giải đấu chuyên nghiệp |
| `year` | Số nguyên | Năm | `{2025, 2026, 2027}` | Năm mùa giải gắn với giải đấu |
| `split` | Chuỗi | Không | `'Spring'`, `'Summer'`, `'Split 1'`, ..., hoặc thiếu (`NaN`) | Giai đoạn thi đấu trong mùa |
| `playoffs` | Số nguyên | Không | `{0, 1}` | Đánh dấu trận vòng loại trực tiếp (`1`) hay vòng bảng (`0`) |
| `date` | Ngày giờ (`datetime64` sau làm sạch) | Thời điểm UTC | `2026-01-01 09:14:49` đến `2026-11-01 11:42:53` | Thời điểm diễn ra trận đấu |
| `game` | Số nguyên | Ván | `>= 1` | Thứ tự ván đấu trong loạt trận |
| `patch` | Chuỗi | Không | `'15.24'`, `'16.01'` .. `'16.20'` | Phiên bản trò chơi của trận đấu (giữ dạng chuỗi để phân biệt `16.01` và `16.10`) |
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
| Nhóm chỉ số trận đấu khác | Số thực / Số nguyên | Vàng, sát thương, điểm, số lượng | `kills`, `deaths`, `assists`, `totalgold`, `dpm`, `goldat10..25`, ... | Các chỉ số giao tranh, kinh tế và diễn biến theo mốc phút 10/15/20/25 |

## 2. Nguồn 2: Thông số tướng Data Dragon (`data/external/datadragon/champion/*.json`)

Gồm **20 tệp JSON** theo từng phiên bản từ `15.24.1` đến `16.20.1` tương ứng với các patch xuất hiện trong tập trận đấu.

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị / Ví dụ | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `id` (`champion_id` sau ghép) | Chuỗi | Không | `'Aatrox'`, `'Kaisa'`, `'MonkeyKing'` | Mã định danh nội bộ của tướng trong Data Dragon |
| `key` | Chuỗi | Không | `'266'`, `'103'` | Mã số định danh dạng chuỗi của tướng |
| `name` | Chuỗi | Không | `'Aatrox'`, `'Kai\'Sa'`, `'Wukong'` | Tên hiển thị chuẩn của tướng |
| `version` | Chuỗi | Không | `'15.24.1'` .. `'16.20.1'` | Phiên bản đầy đủ của gói dữ liệu Data Dragon |
| `patch` | Chuỗi | Không | `'15.24'`, `'16.1'` .. `'16.20'` | Phiên bản chuẩn hoá `major.minor` dùng làm khoá ghép |
| `tags` | Chuỗi | Không | `'Mage \| Assassin'`, `'Fighter'` | Danh sách các lớp tướng ghép thành chuỗi |
| `tag_1` | Chuỗi | Không | `{'Assassin', 'Fighter', 'Mage', 'Marksman', 'Support', 'Tank'}` | Lớp tướng chính (có mặt ở mọi tướng) |
| `tag_2` | Chuỗi | Không | Cùng tập 6 lớp hoặc `NaN` | Lớp tướng phụ (nếu tướng thuộc 2 lớp) |
| `attack`, `defense`, `magic`, `difficulty` | Số nguyên | Điểm đánh giá | `0` – `10` | Chỉ số đặc trưng cơ bản của tướng trong Data Dragon |

## 3. Dữ liệu sau hợp nhất và làm sạch (`data/processed/du_lieu_sach.csv`)

- Hợp nhất trái (`left join`) bảng trận đấu với bảng tra cứu tướng Data Dragon theo khoá `(champion, patch)` (có bước chuẩn hoá tên/id tướng và dự phòng theo tên tướng khi khác patch).
- Làm sạch giữ các trận `datacompleteness == 'complete'`, chuẩn hoá chuỗi, chuẩn hoá `position`, ép kiểu `date` (`datetime64`) và `result` (`Int64`), và loại bỏ bản ghi trùng theo `(gameid, side, position)`.
- Bổ sung 4 cột từ Data Dragon: `champion_id`, `tags`, `tag_1`, `tag_2`. Các dòng `position == 'team'` có `champion` và 4 cột lớp tướng mang giá trị `NaN`.

## 4. Các bảng kết quả phân tích (`ket_qua/bang/*.csv`)

| Tên cột | Bảng sử dụng | Kiểu dữ liệu | Đơn vị | Miền giá trị | Ý nghĩa |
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

## 5. Nguồn 3: Sự kiện cân bằng tướng (`data/external/patch_events.csv`) và bảng kết quả B5 (`ket_qua/bang/b5_anh_huong_buff_nerf.csv`)

### `data/external/patch_events.csv` (272 dòng, patch `16.02` – `16.20`)

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị / Ví dụ | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `champion_name` | Chuỗi | Không | Tên tướng chuẩn Data Dragon (`'Ahri'`, `'Kai\'Sa'`, ...) | Tướng chịu thay đổi cân bằng |
| `event_patch` | Chuỗi | Không | `'16.02'` .. `'16.20'` | Phiên bản áp dụng thay đổi (được chuẩn hoá `major.minor` khi đọc) |
| `event_type` | Chuỗi | Không | `{'buff', 'nerf', 'adjustment'}` | Phân loại chính thức từ Riot Games Patch Notes Highlights |
| `source` | Chuỗi | Không | `'official_riot_patch_notes'` | Nhãn nguồn dữ liệu sự kiện |
| `source_url` | Chuỗi | Không | URL `leagueoflegends.com` | Đường dẫn đối chiếu ghi chú bản vá gốc |

### `ket_qua/bang/b5_anh_huong_buff_nerf.csv` (816 dòng = 272 sự kiện × 3 chỉ số)

| Tên cột | Kiểu dữ liệu | Đơn vị | Miền giá trị | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `champion_name`, `event_patch`, `event_type` | Chuỗi | Không | Như bảng sự kiện | Khoá nhận diện sự kiện |
| `metric` | Chuỗi | Không | `{'win_rate', 'pick_rate', 'ban_rate'}` | Chỉ số theo dõi |
| `denominator_mode` | Chuỗi | Không | `{'games', 'slots'}` | Mẫu số dùng cho `pick_rate`/`ban_rate` (mặc định `games`: tỷ lệ xuất hiện theo trận) |
| `patches_before`, `patches_after` | Chuỗi | Không | Ví dụ `'16.1'`, `'16.2'` | Cửa sổ patch trước và sau dùng để so sánh |
| `games_before`, `games_after` | Số nguyên | Trận đấu | `>= 0` (hoặc trống nếu thiếu cửa sổ) | Số trận kiểm tra ngưỡng `min_games` (tổng trận cửa sổ với pick/ban; số trận có kết quả của tướng với win rate) |
| `champ_games_before`, `champ_games_after` | Số nguyên | Trận đấu | `>= 0` | Số trận duy nhất tướng được pick/ban trong từng cửa sổ |
| `total_games_before`, `total_games_after` | Số nguyên | Trận đấu | `>= 0` | Tổng số trận đấu trong từng cửa sổ patch |
| `rate_before`, `rate_after` | Số thực | Phần trăm (`%`) | `[0, 100]` | Tỷ lệ gộp (pooled rate) trước và sau sự kiện |
| `delta_percentage_points` | Số thực | Điểm phần trăm | `[-100, 100]` | Mức thay đổi `rate_after - rate_before` |
| `status` | Chuỗi | Không | `{'ok', 'below_min_games', 'metric_without_data', 'insufficient_patch_window', 'event_patch_not_in_matches'}` | Trạng thái chất lượng phép so sánh |

### `ket_qua/bang/b6_doi_chung_khong_doi.csv` (8.577 dòng = 2.859 cặp tướng-patch không có sự kiện × 3 chỉ số)

Sử dụng cùng lược đồ cột với `b5_anh_huong_buff_nerf.csv` nhưng mang `event_type = 'unchanged'`. Bảng này làm nhóm đối chứng cùng cửa sổ patch (`patches_before = 1`, `patches_after = 1`), cùng mẫu số `games` và cùng ngưỡng `min_games = 20`, dùng để đối chiếu trực tiếp với `buff`, `nerf`, `adjustment` trên các biểu đồ `h9`–`h11` và trong `ket_qua/tom_tat.json` (`2.859` dòng `ok` cho `pick_rate`/`ban_rate`, `903` dòng `ok` cho `win_rate`).

