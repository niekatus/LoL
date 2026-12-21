# Phan tich co cau lop tuong va tac dong patch trong LoL Esports 2026

## Cau hoi phan tich

Trong du lieu thi dau chuyen nghiep LoL Esports nam 2026 (9.690 tran dau day du sau lam sach), chuong trinh tra loi nam cau hoi sau:

1. Moi lop tuong chiem bao nhieu phan tram so luot chon (`pick`)?
2. Moi lop tuong chiem bao nhieu phan tram so luot cam (`ban`)?
3. Ty le thang (`win rate`) cua tung lop tuong o moi vi tri thi dau (`top`, `jng`, `mid`, `bot`, `sup`) ra sao?
4. Muc do lech co cau lop tuong duoc chon cua tung tran dau so voi trung binh mua giai la bao nhieu?
5. Cac su kien `buff`, `nerf`, `adjustment` theo patch lien he nhu the nao voi bien dong `win_rate`, `pick_rate` va `ban_rate` cua tung tuong?

## Nguon du lieu

- **Oracle's Elixir (du lieu tran dau 2026)**: `data/raw/2026_LoL_esports_match_data_from_OraclesElixir.csv` (118.284 dong tho, 9.857 tran dau, 165 cot gom thong tin giai dau, patch, tuyen thu, tuong pick/ban va ket qua). Nguon cong khai tu Oracle's Elixir cho muc dich nghien cuu va hoc tap.
- **Riot Data Dragon (danh muc tuong theo patch)**: `data/external/datadragon/champion/*.json` (20 tep JSON tu patch `15.24.1` den `16.20.1`, chua `id`, `name`, `tags` xep loai 6 lop tuong). Neu can tai bo sung JSON tu API Data Dragon, chay `python get_patch_data.py` khi co mang.
- **Riot Games Patch Notes 2026 (su kien buff/nerf/adjustment)**: `data/external/patch_events.csv` (272 su kien chinh thuc tu patch `16.02` den `16.20`: 130 `buff`, 111 `nerf`, 31 `adjustment`; kem cot `source` va `source_url` tu `leagueoflegends.com`). Patch `16.01` la cap nhat he thong dau mua (Role Quests / Crit) nen khong gan nhan buff/nerf don le. Neu thieu tep CSV nay, pipeline se du phong suy ra tu thay doi base stats trong Data Dragon va ghi canh bao vao nhat ky.

## Cach chay

Dat tep CSV du lieu tho tai `data/raw/2026_LoL_esports_match_data_from_OraclesElixir.csv`, cac tep JSON Data Dragon tai `data/external/datadragon/champion/`, va bang su kien patch tai `data/external/patch_events.csv`.

Tao moi truong ao, cai dat thu vien va chay toan bo chuong trinh (khong can ket noi mang sau khi da co du lieu):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Chay rieng tung giai doan (theo thu tu `nap` -> `lam-sach` -> `phan-tich` -> `bieu-do`):

```bash
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

Chay bo kiem thu don vi (chi dung du lieu mau trong `tests/du_lieu_mau/`, khong can `data/` hay mang):

```bash
pytest -q
```

## Cau truc thu muc

```text
.
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- get_patch_data.py
|-- tao_bang_ten_tuong.py
|-- data/
|   |-- raw/                  # du lieu goc chi doc
|   |-- external/             # JSON Data Dragon va patch_events.csv
|   |-- interim/              # du lieu trung gian sau ghep nguon
|   `-- processed/            # du lieu sach dung cho phan tich
|-- src/
|   `-- ten_goi/
|       |-- __init__.py       # xuat 6 ham cong khai
|       |-- lop_co_so.py      # he thong ngoai le rieng
|       |-- cau_hinh.py       # doc va kiem tra cau_hinh.yaml
|       |-- nap.py            # lop truu tuong va nap/ghep nguon
|       |-- lam_sach.py       # lam sach va thong ke lam sach
|       |-- phan_tich.py      # tinh ty le pick/ban, winrate, do lech
|       |-- phan_tich_patch.py # so sanh win/pick/ban truoc va sau patch
|       `-- bieu_do.py        # ve va luu bieu do PNG
|-- tests/
|   |-- du_lieu_mau/          # mau nho < 100 KB phuc vu pytest
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_phan_tich_patch.py
|   `-- test_bieu_do.py
|-- notebooks/
|   |-- 1.0-khao-sat-ban-dau.ipynb
|   `-- nhap_phan_tich.ipynb
|-- ket_qua/
|   |-- hinh/                 # 11 bieu do PNG (h1..h11, >= 150 dpi)
|   |-- bang/                 # 6 bang ket qua CSV (b1..b6)
|   |-- tom_tat.json          # tom tat so lieu chinh UTF-8
|   `-- nhat_ky.log           # nhat ky chay gan nhat
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Ten lop | Tep chua | Trach nhiem |
| --- | --- | --- |
| `LoiDuAn` (`ThieuCotError`, `KhongTimThayNguonError`, `KhoaTrungError`, `BangRongError`, `CotToanThieuError`, `CauHinhError`, `DuLieuKhongHopLeError`) | `src/ten_goi/lop_co_so.py` | Dinh nghia he thong ngoai le rieng ke thua tu `Exception` cho toan chuong trinh. |
| `DuongDanDuAn` | `src/ten_goi/cau_hinh.py` | Dong goi cac duong dan dau vao va dau ra da phan giai theo thu muc goc du an. |
| `QuanLyCauHinh` | `src/ten_goi/cau_hinh.py` | Doc, kiem tra tinh hop le cua `cau_hinh.yaml` va cung cap tham so cho cac module. |
| `NguonDuLieu` | `src/ten_goi/nap.py` | Dinh nghia lop truu tuong (`ABC`) quy dinh giao dien doc du lieu tu mot nguon. |
| `NapCsv` | `src/ten_goi/nap.py` | Doc va noi doc cac tep CSV lich su tran dau tu Oracle's Elixir. |
| `NapJson` | `src/ten_goi/nap.py` | Doc cac tep JSON thong tin tuong Data Dragon theo tung phien ban patch. |
| `NapSuKienPatch` | `src/ten_goi/nap.py` | Doc va chuan hoa tep CSV su kien buff/nerf/adjustment theo tuong va patch. |
| `BoNapDuLieu` | `src/ten_goi/nap.py` | Chua hai nguon `NguonDuLieu` va ghep trai bang tran dau voi danh muc tuong theo khoa `(champion, patch)`. |
| `LamSachDuLieu` | `src/ten_goi/lam_sach.py` | Chuan hoa chuoi va vi tri, ep kieu, loc ban ghi day du, loai trung lap va thong ke lam sach. |
| `PhanTichDuLieu` | `src/ten_goi/phan_tich.py` | Tong hop ty le pick/ban, win rate theo lop-vi tri va do lech co cau lop tuong theo tran va giai dau. |
| `PhanTichPatch` | `src/ten_goi/phan_tich_patch.py` | So sanh pooled `win_rate`, `pick_rate`, `ban_rate` truoc va sau su kien buff/nerf/adjustment, tao nhom doi chung `unchanged`, tinh bootstrap CI 95% va kiem tra hoi quy ve trung binh. |
| `VeBieuDo` | `src/ten_goi/bieu_do.py` | Ve va luu bo 11 bieu do PNG do phan giai >= 150 dpi (`h1`..`h8` cho cau 1-4; `h9`..`h11` cho cau 5 khi co bang B5) ma khong goi `plt.show()`. |

## Quyet dinh lam sach du lieu

So lieu doi chieu voi `ket_qua/tom_tat.json` (`118.284` dong tho -> `116.280` dong sach; `thong_ke_lam_sach`: `gia_tri_thieu = 2004`, `ban_ghi_trung = 0`, `kieu_sai = 0`, `danh_muc_chuan_hoa = 4`):

| Khuyet tat gap phai | Cach xu ly | Ly do chon cach do |
| --- | --- | --- |
| Gia tri thieu (`2.004` dong `partial` cua 167 tran; `NaN` o `ban1..ban5`, `tag_2` va chi so theo phut) | Loc giu cac tran `datacompleteness == 'complete'` (loai 2.004 dong `partial`, ghi nhan trong `gia_tri_thieu = 2004`); giu nguyen `NaN` o `ban` va `tag_2` | Neu dung `dropna()` toan bang se xoa nham tuong chi co 1 lop hoac cac tran thieu mot luot cam; nguoc lai giu `partial` se tron lan cac tran chua du thong ke. |
| Ban ghi trung (`0` dong trung trong du lieu 2026) | Loai trung lap theo khoa nghiep vu `(gameid, side, position)`, giu ban ghi dau tien (`ban_ghi_trung = 0`) | Dam bao moi vi tri cua mot doi trong mot van chi tinh mot lan, tranh dem lap khi pipeline chay tren tap du lieu moi. |
| Kieu du lieu va dinh dang de mat thong tin (`0` o loi ep kieu) | Doc `patch` dang chuoi, ep `date` sang `datetime64` va ep `result` sang `Int64` chi giu `{0, 1}` (ngoai tap thanh `pd.NA`) | Doc `patch` thanh so thuc se lam gop nham `16.01` thanh `16.1`, con ep `result` nghiem ngat ngan gia tri la lam sai ty le thang. |
| Danh muc chua chuan hoa va khoa khong khop (`4` o `playername` du khoang trang; `patch` `16.01` vs `16.1.1`) | Cat khoang trang hai dau (`danh_muc_chuan_hoa = 4`), chuoi rong thanh `pd.NA`, chuan hoa `position` va `patch` ve `major.minor`, doi chieu ca `name` va `id` Data Dragon | Khong chuan hoa `patch` va ten tuong se gay truot khoa khi ghep (`tag_1 = NaN`) va tach sai nhom khi tong hop. |

## Ket qua chinh

Tat ca so lieu duoi day trung khop voi `ket_qua/tom_tat.json` va `ket_qua/bang/*.csv` (tren **9.690** tran dau day du, **96.900** luot chon va **95.893** luot cam hop le; tuong 2 lop duoc tinh vao ca hai lop nen tong ty le theo lop > 100%):

1. **Ty le pick theo lop tuong** (`b1_ty_le_chon_cam_theo_lop.csv`):
   - `Mage`: **43.27%** (41.929 luot) — cao nhat
   - `Fighter`: **36.86%** (35.717 luot)
   - `Tank`: **28.41%** (27.530 luot)
   - `Support`: **25.41%** (24.620 luot)
   - `Marksman`: **22.42%** (21.725 luot)
   - `Assassin`: **20.92%** (20.274 luot) — thap nhat
2. **Ty le ban theo lop tuong** (`b1_ty_le_chon_cam_theo_lop.csv`):
   - `Mage`: **44.61%** (42.775 luot) — cao nhat
   - `Fighter`: **39.43%** (37.807 luot)
   - `Assassin`: **27.66%** (26.525 luot)
   - `Support`: **24.53%** (23.519 luot)
   - `Tank`: **23.14%** (22.191 luot)
   - `Marksman`: **19.79%** (18.976 luot) — thap nhat
3. **Win rate theo lop tuong va vi tri** (`b2_ty_le_thang_theo_lop_vi_tri.csv`, nguong `>= 100` van):
   - Cap cao nhat dat nguong: **Support - bot** (**53.68%**, 1.889 van).
   - Cap thap nhat dat nguong: **Marksman - jng** (**46.05%**, 304 van).
   - Theo tung vi tri (dat nguong): `top` cao nhat `Assassin` (**51.19%**) / thap nhat `Tank` (**49.00%**); `jng` cao nhat `Assassin` (**51.02%**) / thap nhat `Marksman` (**46.05%**); `mid` cao nhat `Assassin` (**50.58%**) / thap nhat `Tank` (**46.25%**); `bot` cao nhat `Support` (**53.68%**) / thap nhat `Mage` (**48.29%**); `sup` cao nhat `Assassin` (**51.08%**) / thap nhat `Tank` (**49.15%**).
4. **Do lech co cau lop tuong cua cac tran dau so voi trung binh** (`b4_do_lech_co_cau_tran.csv` va `b3_do_lech_co_cau_giai.csv`):
   - Tren **9.690** tran dau, do lech Total Variation Distance (`0.5 * sum(|p_tran - p_chung|)`, thang `0-1`) co gia tri trung binh **0.1221**, trung vi **0.1180**, do lech chuan **0.0458**, phan vi 95% **0.2035**.
   - Theo do lech tuyet doi trung binh cua ty le 6 lop (diem %): trung binh **7.48** diem %, cao nhat **20.29** diem %.
   - Tran lech xa trung binh nhat: **`LOLTMNT02_434194`** (`KeSPA Cup`) voi TVD **0.3616** (20.29 diem %); tran gan trung binh nhat: **`13100-13100_game_1`** voi TVD **0.0362**.
   - O cap giai dau (`>= 50` van, 38/42 giai dat nguong): giai lech xa nhat la **`KeSPA Cup`** (**0.0844**, 61 van), gan muc chung nhat la **`LRS`** (**0.0090**).
5. **Bien dong win/pick/ban quanh su kien buff/nerf/adjustment** (`b5_anh_huong_buff_nerf.csv`, `b6_doi_chung_khong_doi.csv` va `h9`..`h11_*.png`; nguon `data/external/patch_events.csv`, mau so `pick_rate`/`ban_rate` theo so tran `games`, cua so 1 patch truoc / 1 patch sau, `min_games = 20`, bootstrap CI 95% gom 2.000 lan lay mau lap voi `seed = 420` de minh hoa do bat dinh mo ta):
   - Tong **272** su kien (**816** dong ket qua): **596** dong `ok`, **118** dong `below_min_games`, **51** dong `metric_without_data`, **51** dong `event_patch_not_in_matches` (17 su kien cua patch `16.19` khong co tran dau trong CSV).
   - `buff`: `pick_rate` `3.69% -> 5.43%`, trung binh **+1.73** diem % (trung vi **+0.67**, CI 95% `[+1.11, +2.42]`, **74.17%** tang, `n=120`); `ban_rate` `2.67% -> 4.59%`, **+1.92** diem % (trung vi **+0.21**, CI 95% `[+0.96, +3.06]`, **60.83%** tang, `n=120`); `win_rate` `50.72% -> 49.12%`, **-1.60** diem % (trung vi **-1.28**, CI 95% `[-4.18, +1.29]`, **42.86%** tang, `n=28`).
   - `nerf`: `pick_rate` `10.45% -> 8.83%`, trung binh **-1.63** diem % (trung vi **-0.74**, CI 95% `[-2.54, -0.79]`, **25.71%** tang, `n=105`); `ban_rate` `15.65% -> 13.72%`, **-1.93** diem % (trung vi **-0.65**, CI 95% `[-4.28, +0.49]`, **33.33%** tang, `n=105`); `win_rate` `51.13% -> 50.60%`, **-0.53** diem % (trung vi **-1.58**, CI 95% `[-3.11, +2.10]`, **44.00%** tang, `n=50`).
   - `adjustment`: `pick_rate` `5.96% -> 6.10%`, **+0.15** diem % (CI 95% `[-0.75, +1.13]`, `n=30`); `ban_rate` `8.73% -> 6.84%`, **-1.89** diem % (CI 95% `[-5.73, +0.69]`, `n=30`); `win_rate` `48.29% -> 48.88%`, **+0.60** diem % (CI 95% `[-7.83, +7.38]`, `n=8`). Luu y Riot Patch Highlights gop chung buff/nerf vao `adjustment`, khong du can cu de tu tach `net buff`/`net nerf`.
   - Doi chung `unchanged` (`b6_doi_chung_khong_doi.csv`): `pick_rate` `5.69% -> 5.68%`, **-0.01** diem % (CI 95% `[-0.12, +0.09]`, `n=2.859`); `ban_rate` `5.45% -> 5.46%`, **+0.01** diem % (CI 95% `[-0.14, +0.16]`, `n=2.859`); `win_rate` `50.12% -> 50.07%`, **-0.05** diem % (CI 95% `[-0.66, +0.53]`, `n=903`).
   - Kiem tra tren **cung tap con `win_rate ok`**: `buff` (`n=28`) `pick_rate` **+2.41**, `ban_rate` **+2.90**, `win_rate` **-1.60**; `nerf` (`n=50`) `pick_rate` **-1.85**, `ban_rate` **-3.63**, `win_rate` **-0.53**; `adjustment` (`n=8`) `pick_rate` **-0.03**, `ban_rate` **-7.21**, `win_rate` **+0.60**; `unchanged` (`n=903`) `pick_rate` **-0.02**, `ban_rate` **+0.21**, `win_rate` **-0.05**.
   - **Giai thich `buff / win_rate = -1.60` diem %**: Phep tinh `delta = sau - truoc` da duoc kiem chung khong sai dau; CI 95% `[-4.18, +1.29]` cat qua 0 tren mau nho (`n=28`) va chiu **hoi quy ve trung binh** ro ret: voi `win_rate` truoc patch `< 50%` thi `buff` tang **+2.67** (`n=12`), `nerf` tang **+4.41** (`n=21`), `unchanged` tang **+4.66** (`n=433`); voi `>= 50%` thi `buff` giam **-4.80** (`n=16`), `nerf` giam **-4.11** (`n=29`), `unchanged` giam **-4.39** (`n=470`).
   - **Bo bieu do 11 hinh** (`ket_qua/hinh/`): `h1_pick_rate_theo_lop.png`, `h2_co_cau_pick_theo_giai.png`, `h3_ban_rate_theo_lop.png`, `h4_so_sanh_pick_ban_theo_lop.png`, `h5_win_rate_heatmap.png`, `h6_win_rate_theo_vi_tri.png`, `h7_do_lech_theo_giai.png`, `h8_phan_phoi_do_lech_tran.png`, `h9_win_rate_pre_post_patch.png`, `h10_pick_rate_pre_post_patch.png`, `h11_ban_rate_pre_post_patch.png`.
   - **Gioi han dien giai**: So sanh truoc/sau va CI 95% bootstrap chi mo ta moi lien he va do phan tan mau (khong thay the kiem dinh nhan qua vi con chiu tac dong cua meta, giai dau, thay doi trang bi/he thong va so tran khong deu giua cac patch).

## Moi truong

- **Python**: `3.13.9` (trong moi truong ao `.venv`, phu thuoc ghim phien ban tai `requirements.txt`).
- **He dieu hanh da chay thu**: Linux (Fedora x86_64).
