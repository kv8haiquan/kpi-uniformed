# Mốc phiên bản production

Ghi lại commit đang phục vụ người dùng, để luôn có điểm quay lui xác định.
Cập nhật mỗi lần triển khai.

## Hiện tại

| | |
|---|---|
| **Commit** | `5aa84ae` |
| **Ngắn** | `5aa84ae` |
| **Nhánh nguồn** | `feature/hkg-zalo-giay-moi-tom-tat` (từ `fb44e19`, fast-forward) |
| **Ngày ghi mốc** | 28/11/2026 18:04 |
| **Alembic** | `kpi_dde_theo_quy_20260928` — **KHÔNG migration mới** |

Nội dung: **HKG — Giấy mời họp Zalo kèm tiêu đề (chờ Zalo duyệt) + cron tự chuyển template.**

Code cho phép giấy mời mang `noi_dung`, nhưng **CHƯA bật**: `.env` vẫn
`ZALO_TPL_MOI_HOP=623165`, chưa có `ZALO_NOI_DUNG_TOI_DA_MOI_HOP` (= 0) → hành vi
y như trước. Template mới **674545** (noi_dung 200 ký tự) đang PENDING_REVIEW.

Cron `/etc/cron.d/zalo-cho-duyet-674545` (15 phút/lần, nhật ký
`/var/log/zalo-cho-duyet.log`) chạy `scripts/zalo_cho_duyet_template.py`: khi
674545 ENABLE thì sao lưu `.env` (`.env.bak.<ngày-giờ>-674545`), đặt
`ZALO_TPL_MOI_HOP=674545` + `ZALO_NOI_DUNG_TOI_DA_MOI_HOP=200`, chạy
`--doi-chieu`; khớp → restart `zalo-worker` + `common-backend`; lệch → trả `.env`
về bản lưu, không restart. Mọi kết cục cuối (xong / REJECT / lệch) đều tự xóa
file cron. **Không đổi mốc này khi cron chuyển .env** — chỉ `.env` đổi, code không đổi.

> **Bẫy quay lui:** quay code về `fb44e19` sau khi cron đã chuyển `.env` ⇒ code cũ
> không gửi `noi_dung` cho giấy mời ⇒ Zalo từ chối mọi giấy mời. Trả
> `ZALO_TPL_MOI_HOP=623165` và xóa dòng `ZALO_NOI_DUNG_TOI_DA_MOI_HOP` cùng lúc.

Kiểm chứng: `test_zalo_templates` 77/77 PASS; `--doi-chieu` trên prod 4/4 khớp
sau deploy; script chạy thử trên cây prod → "vẫn chờ duyệt"; nhánh áp dụng thử
trên bản sao backend với pm2 giả (cả ca khớp lẫn ca lệch phải trả `.env`).

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào, không migration.**

### Mốc trước — `f40a02d`

Nội dung: **HKG — Tin Zalo nhắc/thay đổi/hủy họp kèm tiêu đề cuộc họp.**

Theo đề nghị của Văn phòng. Tham số mới `noi_dung` = `cuoc_hop.tieu_de` rút gọn
(tối đa 200 ký tự, cắt ở ranh giới từ + "…"). Chỉ thêm tiêu đề — vẫn KHÔNG gửi
địa điểm/thành phần/tài liệu. Giấy mời KHÔNG đổi.

**Đổi `.env` prod** (bản lưu `.env.bak.20261103-tomtat`):

| Biến | Cũ | Mới |
|---|---|---|
| `ZALO_TPL_NHAC_HOP` | 623236 | 660796 |
| `ZALO_TPL_THAY_DOI_HOP` | 623180 | 660794 |
| `ZALO_TPL_HUY_HOP` | 623182 | 660795 |
| `ZALO_NOI_DUNG_TOI_DA_NHAC_HOP` / `_THAY_DOI_HOP` / `_HUY_HOP` | (chưa có) | 200 |

> **Bẫy:** ID template và giới hạn `noi_dung` phải đổi CÙNG nhau. Quay lui code
> về `acc3e92` mà quên trả `.env` về bản lưu ⇒ code cũ gửi thiếu `noi_dung` ⇒
> Zalo từ chối mọi tin nhắc/thay đổi/hủy họp, không báo lỗi.

Kiểm chứng: `test_zalo_templates` 76/76 PASS; `zalo_xem_template.py --doi-chieu`
trên cây prod 4/4 khớp; gửi thử chế độ development tới số QTV OA cả 3 template,
Zalo nhận 3/3; sau restart `zalo-worker` khởi động `enabled=True dry_run=False`,
8 dịch vụ 200.

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào, không migration.** Tin đã xếp
hàng trước 20:19 giữ template + tham số cũ (vẫn ENABLE) nên vẫn gửi được.

### Mốc trước — `c6abbaf`

Nội dung: **Common — Sổ tay số: cho phép tải nguyên tệp về máy.**

Đổi quyết định cùng ngày (02/11): người dùng được tải tệp HTML của sổ. Bỏ mã chặn
`<a download="*.html">` và CSS ẩn 4 nút tải (`#btn-tai-sotay`, `#nk-tai`, `#dlBtn`,
`#admBuild`); người dùng tải bằng chính các nút sẵn có trong sổ.
`so-tay-nhung.ts` nay chỉ còn ép SheetJS 0.18.5 → 0.20.3.

> **Bẫy:** chạy từ blob URL, sổ dựng tệp tải về từ **bản chụp DOM lúc nạp trang**,
> không lấy tệp gốc trên máy chủ. Mọi thứ chèn vào HTML ở `so-tay-nhung.ts` đều đi
> theo bản tải về — không chèn mã chỉ có nghĩa trên nền tảng.

Kiểm chứng: Chromium headless — nút tải hiện ở cả hai sổ, tải được
`So_tra_cuu_loi.html`, `So-tay-kiem-tra-noi-bo.html`, `So-nhat-ky-Doan_V2.2.html`;
bản tải không chứa mã nền tảng, 0 lỗi JS. Trên prod: `/so-tay` → 200, API không
token → 401, bundle mới không còn `KPI_SO_TAY_CHAN_TAI`.

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào, không migration.**

### Mốc trước — `69a2a22`

Nội dung: **Common — Sổ tay số (chỉ xem trực tuyến).**

Đăng 2 tệp HTML một-tệp của phòng nghiệp vụ cho **mọi công chức đã đăng nhập**:
Sổ tay kiểm tra nội bộ (QĐ 459/QĐ-CHQ, kèm 19 biểu mẫu, Sổ nhật ký Đoàn — 9 MB) và
Sổ tra cứu lỗi hải quan (TCCB, V1.0 ngày 08/10/2026). Mục "Sổ tay số" trên sidebar.

- Tệp nằm ở **`/var/data/kpi/uploads/so-tay/`** (KHÔNG trong git) — cron sao lưu
  uploads đã bao, nginx không có location nào trỏ tới. **Thay bản mới: chép đè tệp
  cùng tên, không build, không restart.** Phiên bản/ngày đọc thẳng từ tệp.
- Phục vụ qua `GET /api/common/v1/so-tay[/{ma}]` (bắt buộc JWT); FE lấy bằng axios →
  blob URL cùng origin → iframe. Không đặt tĩnh được vì sổ ghi rõ "không đăng tải
  công khai" mà JWT nằm ở localStorage — nginx không soát đăng nhập được.
- **Không cho tải nguyên tệp** (quyết định 02/11): `frontend/src/lib/so-tay-nhung.ts`
  chèn mã lúc hiển thị, chặn `<a download="*.html">` và ẩn 4 nút tải; biểu mẫu
  .docx/.pdf, Xuất Excel vẫn tải được. Đồng thời ép SheetJS 0.18.5 (CVE-2023-30533,
  CVE-2024-22363) về 0.20.3. Làm ở tầng hiển thị để bản cập nhật của TCCB không xoá mất.

> **Bản mới của Sổ tay KTNB phải giữ giao kèo postMessage** `FORM_SHOW_PDF` /
> `QD459_SHOW_PDF` — trong iframe sổ không tự mở PDF mà nhờ trang cha. Nếu tác giả
> đổi id các nút tải, cập nhật danh sách ẩn trong `so-tay-nhung.ts`.

Kiểm chứng: `test_so_tay.py` **11/11 PASS** (401, 404, chống path traversal); 2 tệp
thật trên Chromium headless **16/16 kiểm tra đạt, 0 lỗi JS**; trên prod: API không
token → 401, `/so-tay` → 200, `/files/so-tay/...` → 404.

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào, không migration.**

### Mốc trước — `d8762c2`

Nội dung: **KPI — gỡ tính năng "kê khai lại tiêu chí đ cấp quý".**

Miếng vá này sinh ra để chữa chuyện điểm quý lấy **MIN ba tháng**: một tháng bị 50%
kéo cả quý xuống 50%, nên cho lãnh đạo kê khai lại đ ở cấp quý rồi lấy `max`. Từ
Q3/2026 (mốc `67bda67`) d/đ/e kê **một lần cho cả quý**, không còn MIN — miếng vá
thành thừa, lại là ô nhập thứ hai cho cùng một chỉ số nên dễ gây nhầm.

**Gỡ KHÔNG hồi tố** (quyết định người dùng 29/09):

- API không còn nhận `dd_quy_ke_khai` / `dd_quy_ghi_chu` / `dd_quy_phe_duyet`; ô nhập
  của lãnh đạo và ô "chốt mức đ" của người duyệt đã bỏ khỏi giao diện.
- Phần tính điểm chỉ còn áp miếng vá cho kỳ **TRƯỚC** mốc `DDE_THEO_QUY_TU`, nên điểm
  quý I và II/2026 giữ nguyên.

> **Vì sao không gỡ hồi tố:** đo trên prod trước khi quyết — gỡ cả quý II sẽ làm
> **20ZZ-0084 tụt từ loại A xuống B** (90,31 → 84,48) và 20ZZ-0105 giảm 5,83 điểm.
> Chỉ 10 phiếu từng dùng tính năng này (quý II: 5, quý III: 5), tất cả đều kê 100%.

> **Cột và dữ liệu cũ GIỮ NGUYÊN**, không migration. Endpoint *trả lại phiếu* nay
> KHÔNG xoá `dd_quy_phe_duyet` nữa — không ai nhập lại được thì xoá đi là mất vĩnh
> viễn số liệu mà điểm quý II đang dựa vào.

Kiểm chứng: `test_bo_ke_khai_lai_dd.py` **4/4 PASS**; toàn bộ backend **158 PASS /
2 FAIL** (hai test đỏ sẵn từ trước); `tsc --noEmit` sạch; build Next.js PASS. **Đối
chiếu điểm quý của cả 55 lãnh đạo trước/sau ở quý I, II, III/2026: 0 người đổi điểm.**

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào, không migration.**

### Mốc trước — `60b8932`

Nội dung: **KPI — xem tổng hợp phiếu Mẫu 02 toàn Chi cục (chỉ đọc).**

Quyền xem phiếu đánh giá quý xưa nay bám theo phạm vi DUYỆT, nên ai không duyệt
phiếu của người khác thì không xem được phiếu người đó. Đo trên prod 28/09: trong
**450 phiếu quý III, 439 phiếu chỉ mỗi Trưởng đơn vị của người đó nhìn thấy**; Chi
cục trưởng xem được 7; TCCB — nơi phải tổng hợp hồ sơ nộp trước ngày 23 tháng cuối
quý — không xem được phiếu nào.

Mở quyền **XEM (CHỈ ĐỌC)** toàn Chi cục cho **CCT, PCCT, TCCB** và cờ
`can_view_all_units`, gom về một chỗ duy nhất `app/core/quyen_xem_phieu.py`:

- `in_bang_ke._load_cc_cho_in_boi_tdv`: nhóm này tải được phiếu + bảng kê của MỌI
  công chức (hai endpoint phiếu THÁNG dùng chung hàm quyền nên mở theo).
- `GET /phieu-danh-gia-quy/toan-chi-cuc` và `.../export` — lọc theo đơn vị, trạng
  thái, xếp loại, tìm theo tên/mã; số đếm tính trên TOÀN BỘ kết quả lọc; Excel một
  sheet 17 cột.
- Trang `/phieu-tong-hop` — xem thẳng nội dung Mẫu 02 không phải tải .docx; mục
  "Tổng hợp phiếu 02" trên sidebar, cùng nhóm quyền với Đối soát đánh giá.

> **CỐ Ý KHÔNG mở cho Trưởng đơn vị xem đơn vị khác** — phiếu chứa nhận xét cá nhân
> và phần "hạn chế, khuyết điểm". Quyết định 29/09; mở thêm sau chỉ là một dòng
> trong `quyen_xem_phieu.py`.

> **Quyền DUYỆT KHÔNG đụng tới:** `_co_quyen_duyet` giữ nguyên, có test khoá lại.
> Trang tổng hợp không có thao tác ghi nào.

> **Người CHƯA soạn phiếu vẫn có một dòng** (trạng thái NHAP, `id = null`) — đây là
> nhóm TCCB cần thấy nhất khi đi đòi hồ sơ, không được lọc mất.

Sửa kèm một lỗi phát hiện khi viết test: lọc người "không thuộc diện đánh giá" theo
**mã vai trò** (`TCCB`, `SUPER_ADMIN`) để lọt tài khoản quản trị vào bảng, vì tài
khoản đó mang mã `ADMIN` còn cấp bậc mới là `SUPER_ADMIN`. Đã đổi sang lọc theo
**cấp bậc**. `doi_soat_danh_gia.py` vẫn lọc theo cách cũ → nhiều khả năng tài khoản
admin đang lọt vào bảng đối soát; chưa sửa, chờ xác nhận.

Kiểm chứng: `test_phieu_tong_hop.py` **12/12 PASS** (toàn bộ chỉ đọc); toàn bộ
backend **154 PASS / 2 FAIL** (hai test đỏ sẵn từ trước); `tsc --noEmit` sạch; build
Next.js PASS. Đo trên bản sao dữ liệu prod: bảng tổng hợp **542 dòng / 0,19s**,
Excel **109 KB / 0,33s**. Sau phát hành: API không token trả 401 đúng như mong đợi.

Ảnh hưởng dữ liệu đang chạy: **KHÔNG sửa dòng nào, không migration** — mọi đường mới
đều là đọc.

Còn nợ: tải hàng loạt .docx theo ZIP; trang Đối soát mới chỉ có theo THÁNG trong khi
từ Q3/2026 kỳ đánh giá đã sang quý.

### Mốc trước — `67bda67`

Nội dung: **KPI — lãnh đạo kê d/đ/e một lần cho cả quý (Mẫu 02B, CV 21169).**

Mẫu 02B kèm công văn chỉ có MỘT ô cho mỗi chỉ số d/đ/e trong cả quý, trong khi
phần mềm bắt lãnh đạo kê ba lần mỗi quý rồi lấy **MIN ba tháng** khi tính điểm quý
— quy ước nội bộ, không có trong công văn, khiến một tháng 50% kéo cả quý xuống
50% dù hai tháng kia đạt 100%.

Từ **Quý III/2026** (mốc `DDE_THEO_QUY_TU`, dời mốc là quay lui được), phiếu d/đ/e
của quý **neo vào bản ghi `danh_gia_dde` của tháng cuối quý** (T3/T6/T9/T12); hai
tháng còn lại đọc xuyên sang. Điểm quý lấy thẳng giá trị phiếu quý, **không còn
MIN**; kỳ trước mốc giữ nguyên MIN. Mọi điểm đọc (điểm quý, điểm KPI tháng của
lãnh đạo V1+V2, báo cáo, xuất Excel) đều đi qua `thang_neo_dde`.

> **CHỐT CHẶN `BIZ_008`:** duyệt / trả lại trên bản ghi KHÔNG phải tháng neo bị từ
> chối. Nếu không, duyệt một bản tháng 7 sẽ chẳng ảnh hưởng gì tới điểm quý mà
> người duyệt vẫn tưởng là đã xong.

> **KHÔNG FALLBACK (quyết định 28/09):** thiếu phiếu quý thì d/đ/e lấy mặc định
> 100%, KHÔNG lùi về đọc bản tháng 7/8. Chỗ hở phải biết: lãnh đạo có bản tháng đã
> duyệt mang 50% rồi không kê phiếu quý sẽ được 100% thay vì 50% như cách MIN cũ.
> Đo ngày 28/09: **không ai** đang ở tình huống này. Bù lại bằng việc nhắc kê phiếu
> quý, không bằng fallback tự động.

**Migration cần thao tác tay trước khi chạy:** bảng `danh_gia_dde` thuộc sở hữu
`postgres` chứ không phải `kpi_user` (17/37 bảng public như vậy), Alembic chạy bằng
`kpi_user` sẽ dừng với `must be owner of table`. Đã chạy trước khi triển khai:
`ALTER TABLE danh_gia_dde OWNER TO kpi_user;` — 206 dòng dữ liệu nguyên vẹn.

Kiểm chứng: `test_dde_theo_quy.py` 9/9 PASS; toàn bộ backend 142 PASS / 2 FAIL (hai
test đỏ sẵn từ trước, đã đối chứng bằng cách cất thay đổi đi chạy lại); FE
`ky-tieu-chi.test.ts` 13/13 PASS; build Next.js PASS. **Đối chiếu điểm quý của toàn
bộ 55 lãnh đạo trước/sau thay đổi ở quý I, II, III/2026 trên bản sao dữ liệu: 0
người đổi điểm.** Đo lại trên chính production sau khi phát hành: 24 lãnh đạo có
d/đ/e quý III đã duyệt, **0 người lệch**.

Ảnh hưởng dữ liệu đang chạy: **không sửa dòng nào.** Migration chỉ thêm một cột mặc
định `false`. Các bản T9 sẵn có trở thành phiếu quý III luôn — không ai phải nhập
lại (cột cờ `la_phieu_dde_quy` chỉ bật khi ghi mới; việc đọc dựa vào THÁNG NEO chứ
không dựa vào cờ). Dữ liệu d/đ/e theo tháng của T7/T8 giữ nguyên để tra cứu.

Việc phải làm sau phát hành: nhắc **18 lãnh đạo** có bản T7/T8 nhưng chưa có bản T9
kê phiếu quý III cho đủ hồ sơ; báo người duyệt biết bản T7 của 20ZZ-0231 (đ = 50,
đang chờ duyệt) nay không duyệt được nữa và không còn được tính — người này cần kê
lại phiếu quý III.

### Mốc trước — `08cf400`

Nội dung: **KPI — kê khai có ngày thực hiện từ 16/9/2026 tính vào quý IV.**

Hồ sơ đánh giá quý phải nộp ngày 23 của tháng cuối quý (CV 21169), nên công việc
làm sau mốc chốt số liệu không kịp vào hồ sơ quý đó. Quyết định của Chi cục: kê
khai có **NGÀY THỰC HIỆN** từ 16/9/2026 trở đi tính sang quý IV.

**Phạm vi cố ý hẹp** (quyết định 22/09):
- Chỉ phần điểm tính từ KÊ KHAI CÔNG VIỆC (a/b/c) đi theo mốc ngày — cũng là phần
  điểm lãnh đạo cộng SP cấp dưới.
- Điểm **THÁNG 9 giữ nguyên trọn 1–30/9** để tra cứu.
- Không đụng d/đ/e, tiêu chí chung, HĐLĐ 111 (điểm từ VB714 theo tháng).
- Một lần cho Q3→Q4/2026; các quý khác vẫn chia theo tháng — có test khoá lại.

Cách làm: `cac_thang_ke_khai_cua_quy(quy, nam)` trả (tháng, từ ngày, đến ngày) —
quý III ra `[(7,·,·), (8,·,·), (9, ·, 15/9)]`, quý IV ra `[(9, 16/9, ·), (10..12)]`.
Các hàm tính nhận thêm cửa sổ ngày: `tinh_diem_kpi_70`/`_v2`,
`tinh_diem_kpi_70_lanh_dao`, `calc_kpi_lanh_dao_v2`.

> **BẢN THIẾU NGÀY THỰC HIỆN — quyết định phải nhớ:** 16 bản của tháng 9/2026 bỏ
> trống trường này (trường không bắt buộc nhập). Chúng được giữ ở **quý GỐC**:
> lọt vào vế "đến ngày" và bị loại khỏi vế "từ ngày". Nếu lọc cứng theo ngày ở cả
> hai vế thì số bản đó rơi khỏi CẢ HAI quý và biến mất khỏi mọi bảng điểm mà
> không ai phát hiện.

Tháng 9 khi chuyển sang quý IV vẫn tôn trọng thai sản / chưa về Chi cục của chính
tháng đó, nhưng KHÔNG cộng vào `so_thang_thuc_te` — nếu không, mẫu số điểm tiêu
chí chung quý IV bị chia cho 4 tháng thay vì 3. Kèm ghi chú hiển thị ở cả hai quý
để không ai tưởng điểm bị tính sai.

Kiểm chứng: 6 test mới, then chốt là ca "SP nửa đầu + SP nửa sau = SP trọn tháng"
chạy trên 15 công chức (không rơi bản nào) và ca "bản thiếu ngày ở lại quý cũ".
Đo tay: 20ZZ-0315 có 11.705,2 SP tháng 9 đều thực hiện từ 16/9 → chuyển trọn sang
quý IV. `DB_NAME=kpi_haiquan_test pytest tests/` → 133 passed (2 test đỏ sẵn có),
chạy lại trên bản sao dữ liệu ngày 28/09 trước khi phát hành.

Diện ảnh hưởng: **640 bản kê khai của 131 công chức** chuyển từ quý III sang quý
IV. Báo cáo xếp loại quý và phiếu in quý tự theo mốc mới vì dùng chung hàm tính.
Lúc phát hành, 13 báo cáo xếp loại quý III đều còn ở trạng thái NHAP nên không có
hồ sơ đã chốt nào bị đổi số.

Ảnh hưởng dữ liệu đang chạy: không sửa dòng nào — chỉ đổi cách gom khi tính.

### Mốc trước — `11791c7`

Nội dung: **KPI — sửa ba sai lệch của điểm quý, phát hiện khi rà lại trên dữ liệu thật.**

**1. HĐLĐ 111 bỏ sót tháng đã tự chấm.** `tinh_diem_kpi_70_hdld_vb714` luôn đọc
cột `diem_ql` (cấp quản lý chấm), kể cả khi `tam_tinh=True` đã lấy về bản
CHO_DUYET. Bản chưa duyệt thì `diem_ql` trống → a=b=c=0 → điểm tháng ra 0 → và vì
bộ lọc `_co_diem` đòi điểm > 0 nên tháng đó bị **loại khỏi trung bình quý**. Trong
khi trang Đánh giá đọc `diem_tu` ở tab Tạm tính.

> Ca thật **20ZZ-0531** (HQCK cảng Vạn Gia): T7 đã duyệt 62,7667 · T8 tự chấm 100
> (trang tháng hiện 70) · T9 nháp. Điểm quý tạm tính ra **62,7667** thay vì
> **66,3833** vì bỏ hẳn tháng 8. Sau sửa, đo lại trên chính production: T7 =
> 62,7667 · T8 = 70,0 · quý tạm tính = 66,3833 (2/3 tháng) · chính thức = 62,7667
> (1/3 tháng). Lỗi ảnh hưởng mọi HĐLĐ 111 có tháng tự chấm mà lãnh đạo chưa duyệt.

**2. Tiêu chí chung quý hiện 0/30 cho 527/541 người (97%).**
`_lay_tc_chung_thang` đọc `diem_tieu_chi_chung` — cột chỉ ghi khi phiếu ĐƯỢC
DUYỆT, mà phiếu Quý III mới 14/158 đã duyệt. Trang Đánh giá vốn đã tải sẵn phiếu
quý (vì tháng đang chọn chính là tháng neo) nên nay dùng luôn nó cho thẻ điểm 30,
đúng như chế độ tháng: tab Tạm tính hiện điểm tự chấm, tab Chính thức chỉ hiện khi
đã duyệt. **Ngữ nghĩa `diem_tc_quy` ở API xếp loại quý GIỮ NGUYÊN** (chỉ đếm điểm
đã duyệt) để không đụng báo cáo quý của đơn vị.

**3. Tab Tạm tính / Chính thức không tác dụng với điểm KPI quý.** Endpoint
`/xep-loai-quy/chi-tiet` không nhận `tam_tinh`, luôn chạy mặc định True. Nay nhận
tham số (mặc định vẫn True cho các nơi gọi khác) và hai trang Đánh giá truyền tab.

Kèm theo, theo yêu cầu người dùng:
- **Không làm tròn khi tính**: bỏ `.quantize(0.01)` ở `tb_3_tieu_chi` và
  `kpi_70_tu_tb`; điểm KPI-70 tính lại từ chi tiết thay vì lấy số đã cắt 2 chữ số
  trong `hdld_danh_gia.diem_kpi_70` — trước đây cùng một tháng ra 62,77 ở chế độ
  này và 62,7667 ở chế độ kia. Hiển thị vẫn cắt số lẻ (`formatScore`, truncate).
- **Bỏ bảng chi tiết từng tháng** ở hai trang Đánh giá, thay bằng một dòng ghi chú
  khi điểm quý dựng từ thiếu tháng — **355/541 người** đang ở tình trạng đó (283
  người có 2/3 tháng, 68 người 1/3, 4 người 0/3), không nói ra thì họ tưởng điểm
  đã chốt.
- Đổi năm xử lý ngay trong handler thay vì `useEffect` gọi `setState` (eslint từ
  12 vấn đề còn 9).

Ghi nhận thêm một nợ kỹ thuật chưa gây sai số: nhánh dự phòng "tạm tính" cho lãnh
đạo trong `tinh_diem_quy` gọi công thức V1 cũ (đếm công việc) trong khi nhánh
chính thức dùng V2 (cộng SP cấp dưới) — quét cả 54 lãnh đạo, **0 người** rơi vào
nhánh này.

Kiểm chứng: 2 test mới khoá ca 20ZZ-0531 và ca không làm tròn;
`DB_NAME=kpi_haiquan_test pytest tests/` → 127 passed (2 test đỏ sẵn có từ trước);
vitest 11/11; `build_frontend.sh` và `tsc` sạch. Sau triển khai: 8/8 dịch vụ health
200, và đo lại chính 20ZZ-0531 trên production cho đúng con số nêu trên.

Ảnh hưởng dữ liệu đang chạy: không sửa dòng nào — thay đổi ở tầng tính và hiển thị.

### Mốc trước — `9b49390`

Nội dung: **KPI — bộ chọn kỳ (Tháng 1–7, Quý III, Quý IV) ở trang Đánh giá và trang Tiêu chí chung.**

Sau khi chuyển sang kỳ quý, ba trang cá nhân vẫn chỉ chọn được Tháng 1–12: công
chức không xem được điểm quý — thứ nay quyết định xếp loại — mà cũng không xem lại
được các tháng đã chấm xong hồi đầu năm.

**Bộ chọn dựng từ hai mốc**, không cắm cứng số tháng:
- `TC_THEO_QUY_TU = (2026, 3)` — từ đây kỳ là quý.
- `THANG_XEM_LAI_DEN = (2026, 7)` — vẫn hiện mục **Tháng** đến mốc này. Chọn tháng 7
  vì đó là tháng cuối cùng chấm xong theo tháng (517 đơn đã duyệt); tháng 8 chấm dở
  322/458 rồi dừng khi chuyển kỳ.

Kết quả: 2026 ra Tháng 1…7 + Quý III + Quý IV · 2025 ra 12 tháng · 2027 ra 4 quý.
Mặc định là quý hiện hành theo đồng hồ hệ thống; sang tháng 10 tự nhảy Quý IV.

**Bất biến phải giữ:** lựa chọn kỳ lưu bằng MỘT số tháng (quý mang số tháng cuối
quý — Quý 3 là 9). Cách này chỉ đúng khi mốc xem lại KHÔNG rơi vào tháng cuối quý;
đổi mốc thành 9 hay 12 thì "Tháng 9" và "Quý III" trùng giá trị, chọn cái này nhảy
sang cái kia. Đã khoá bằng test riêng trong `src/__tests__/ky-tieu-chi.test.ts`.

**Backend — một cờ đọc lịch sử.** Từ 18/09 mọi truy vấn tiêu chí bị quy về tháng
neo, nên 517 đơn của tháng 7 còn nguyên trong CSDL mà không đường nào đọc ra. Thêm
tham số `theo_dung_thang` cho HAI endpoint ĐỌC (`/danh-gia/tieu-chi/thang/…` và
`/danh-gia/tieu-chi/cong-chuc/…`), mặc định tắt để giữ nguyên hành vi đã phát hành;
kỳ trả về là `THANG_LICH_SU` để giao diện dán nhãn. **Đường GHI không nhận cờ** —
tự chấm, duyệt, điều chỉnh vẫn vào phiếu quý.

> Bẫy đã xử lý: gọi TRỰC TIẾP hàm endpoint (test hoặc code nội bộ) nhận nguyên
> object `Query(False)` — vốn truthy — chứ không phải `False`, nên cờ tự bật. Nay
> ép về bool thật ngay trong thân hàm. Test bắt được ca này.

**An toàn ở trang tự chấm:** tháng lịch sử để form CHỈ ĐỌC — khoá ô nhập, ẩn nút
Lưu nháp và Gửi phê duyệt, kèm banner. Nếu để form mở, công chức tưởng đang sửa
tháng 7 nhưng thực ra ghi đè phiếu Quý III đang có hiệu lực — lỗi âm thầm, người
dùng không thể tự phát hiện.

**Chế độ Quý** ở `/danh-gia` và `/danh-gia-v2`: ba thẻ điểm lấy từ điểm quý lũy kế
(API `/xep-loai-quy/chi-tiet` đã có sẵn, công chức gọi được cho chính mình), thêm
bảng tổng hợp ba tháng, ẩn danh sách bản kê khai (muốn xem chi tiết thì chọn đích
danh tháng đó). Sửa cả `/danh-gia` vì trang này vẫn phục vụ 106 HĐLĐ 111 — các đối
tượng khác bị `router.replace` đá sang v2.

Kiểm chứng: 11 test vitest mới cho logic kỳ; `DB_NAME=kpi_haiquan_test pytest
tests/` → 125 passed (2 test đỏ sẵn có từ trước); `build_frontend.sh` và
`tsc --noEmit` sạch. Ba test đỏ của `tai-lieu-upload` cũng đã đỏ sẵn trên code gốc
(đối chứng bằng `git stash`). Sau triển khai: 8/8 dịch vụ health 200,
`kpihaiquan.vn` 200, dữ liệu tháng 7 còn nguyên 517 đơn.

Ảnh hưởng dữ liệu đang chạy: không sửa dòng nào.

### Mốc trước — `6fef2e7`

Nội dung: **KPI — báo cáo xếp loại THÁNG chuyển sang chế độ CHỈ XEM; sửa điểm tiêu chí chung chuyển về màn báo cáo QUÝ.**

Đợt `41058a3` (18/09) xử lý kỳ tháng bằng cách **ẩn** tab khỏi giao diện. Cách đó
sai ở hai điểm, đợt này sửa cả hai.

**Gốc rễ 1 — ẩn ở giao diện không phải là chặn.** Năm endpoint ghi của báo cáo
tháng (`de-xuat`, `gui-duyet`, `quyet-dinh`, `phe-duyet`, `tra-lai`) vẫn mở: ai
còn giữ link cũ `/xep-loai?tab=bao-cao` hoặc gọi thẳng API vẫn sửa và **phê duyệt
được báo cáo tháng 7, 8, 9/2026**. Nguy hiểm nhất là `phe-duyet` — nó đặt
`is_khoa` cho mọi `danh_gia_thang` của tháng đó, nên nếu rơi vào THÁNG NEO (T9)
thì khoá luôn phiếu tiêu chí của cả quý, công chức hết sửa được. Nay chặn ở
backend; giao diện chỉ phản ánh điều đó.

**Gốc rễ 2 — ẩn tab làm mất đường tra cứu** 35 báo cáo tháng đang có của T7–T12
(khoảng 1.400 dòng chi tiết). Quyết định người dùng 21/09: mở lại để XEM, đồng
thời **gỡ** chốt chặn "không lập mới" thêm hôm 18/9 — mở tháng nào cũng dựng được
bản nháp để tra cứu, vẫn tự tính lại điểm nên số liệu khớp điểm quý mới.

Thay đổi:
- `ky_bao_cao_thang_chi_doc` + `_chan_neu_ky_thang_chi_doc` gắn vào đúng 5 endpoint
  ghi; các đường đọc (`get_bao_cao_chi_tiet`, `danh-sach`, `cho-phe-duyet`,
  `thong-ke`, xuất Excel) KHÔNG đụng tới
- `get_bao_cao_don_vi` trả `can_edit`/`can_approve` = false kèm cờ `chi_doc` và
  `ly_do_chi_doc` cho banner
- Giao diện: tab hiện lại với nhãn "Đánh giá tháng (chỉ xem)", ẩn mọi nút ghi kể
  cả "Sửa điểm TC chung" (nút này trước nay bỏ qua `can_edit`, bật cho CCT/TDV/
  admin ở mọi trạng thái); màn CCT lấy quyền duyệt từ vai trò chứ không qua API
  nên chặn thêm ngay tại tab
- **Thêm nút "Sửa điểm TC" vào màn báo cáo QUÝ** (cả view Trưởng đơn vị và view
  CCT), modal nhận tháng cuối quý = tháng neo của phiếu tiêu chí
- Sửa nhãn đánh lừa: modal và trang Điều chỉnh điểm TC vẫn ghi "Tháng 7/2026"
  trong khi từ 18/9 backend đã quy về tháng neo, tức đang sửa điểm **Quý 3** —
  nay ghi đúng nhãn kỳ

Sau đợt này, điểm tiêu chí chung của quý sửa được ở đúng ba nơi, đều mang nhãn
quý: lúc duyệt (tab Duyệt tiêu chí) · màn báo cáo quý (mới) · trang Điều chỉnh
điểm TC.

Kiểm chứng: `DB_NAME=kpi_haiquan_test pytest tests/` → **123 passed**, 6 test mới
gồm ca "cả 5 endpoint ghi trả 400 và dữ liệu không suy suyển một dòng" và ca
"phê duyệt bị chặn ⇒ không bản ghi nào của tháng neo bị khoá nhầm"; kèm ca không
hồi tố (kỳ đến hết Q2/2026 vẫn sửa bình thường). Hai test đỏ còn lại đã đỏ sẵn
trên code gốc. `build_frontend.sh` và `tsc --noEmit` sạch. Sau triển khai: 8/8
dịch vụ health 200, `kpihaiquan.vn` 200.

Ảnh hưởng dữ liệu đang chạy: không sửa dòng nào. Bốn báo cáo tháng đang ở
`CHO_PHE_DUYET` (3 của T7, 1 của T8) giữ nguyên trạng thái — hồ sơ dở dang của kỳ
cũ, chỉ còn xem được.

Quay lui: chế độ chỉ-đọc dùng chung mốc `TC_THEO_QUY_TU` trong
`app/core/ky_tieu_chi.py`; đặt `(9999, 1)` rồi phát hành lại là trở về như cũ.
Không có migration nào để gỡ.

### Mốc trước — `41058a3`

Nội dung: **KPI — chấm tiêu chí chung theo QUÝ từ quý III/2026 (Công văn 21169).**

Công văn số 21169/CHQ-TCCB ngày 28/8/2026 của Cục Hải quan và công văn triển khai
của Chi cục (đã ký): *"Từ quý III/2026, kỳ đánh giá, xếp loại trên Phần mềm được
thiết lập theo quý"*, giao hoàn thành **trước kỳ đánh giá quý III**. Hồ sơ quý nộp
chậm nhất **ngày 23 tháng cuối quý** — với quý III là 23/9/2026, năm ngày sau khi
phát hành bản này. Công văn cũng **thay thế 6 công văn cũ** của Chi cục, trong đó
có CV 1909 hướng dẫn đánh giá hằng tháng ⇒ kỳ đánh giá THÁNG hết hiệu lực.

**Cách làm — phiếu tiêu chí của quý NEO ở tháng cuối quý.** Không tạo bảng mới:
việc chấm và duyệt chỉ diễn ra trên MỘT bản ghi `danh_gia_thang` — bản ghi tháng
cuối quý (T3/T6/T9/T12), đánh dấu bằng cột mới `la_phieu_tc_quy`. Hai tháng còn
lại đọc xuyên sang bản ghi neo qua `app/core/ky_tieu_chi.py`. Lý do chọn hướng
này: toàn bộ luồng duyệt 2 cấp (tự chấm · duyệt · từ chối · trả lại · duyệt hàng
loạt · lịch sử · khoá CCT · xử lý đơn mồ côi khi chuyển đơn vị) khoảng 1.300 dòng
backend và màn hình duyệt 1.568 dòng được tái dùng NGUYÊN VẸN; dựng bảng riêng
nghĩa là viết lại tất cả, không khả thi trong năm ngày.

**Nguyên tắc an toàn: chỉ đổi nơi ĐỌC, không ghi đè dữ liệu cũ.** KHÔNG đồng bộ
ngược điểm quý vào bản ghi T7/T8 — việc đó sẽ đè 517 + 322 đơn đã duyệt trên
production và không hoàn tác được. Đổi lại, tám điểm đọc phải rà đủ:
`xep_loai_quy_helpers._lay_tc_chung_thang` (cửa vào của TOÀN BỘ điểm quý),
`bao_cao_xep_loai` (2 chỗ), `xep_loai_moi` (2 chỗ), `in_bang_ke` (phiếu tháng +
phiếu quý), `doi_soat_danh_gia` (bỏ qua thì báo nhầm cả 544 người "chưa chấm"),
`phieu_danh_gia_thang`/`_quy`, `export_bao_cao`.

Phiếu quý 02A/02B nay lấy thẳng chi tiết của phiếu quý, bỏ bước gộp trung bình
ba tháng. Kỳ tháng bị chặn LẬP MỚI (báo cáo xếp loại tháng + phiếu đánh giá
tháng) và ẩn khỏi giao diện; bản ghi cũ vẫn xem và in bình thường.

Kiểm chứng trước khi phát hành, trên `kpi_haiquan_test` nhân bản từ prod:
**116 passed** (11 test mới đều PASS), trong đó phép thử **không hồi tố** đối
chiếu 160 bản ghi thật của T1/T4/T5/T6 2026 — điểm trước và sau giống hệt — và
phép thử luồng thật: CC gửi duyệt → lọc bằng tháng 7 vẫn ra phiếu quý → Phó
duyệt cấp 1 → Trưởng duyệt cấp 2 → cả ba tháng đọc ra cùng con điểm. Hai test đỏ
còn lại (`test_bao_cao_da_phe_duyet_bao_400`, `test_cct_no_assignment_empty_scope`)
đã đỏ SẴN trên code gốc, đã đối chứng bằng cách stash thay đổi và chạy lại.
Sau triển khai: 8/8 dịch vụ health 200, `kpihaiquan.vn` 200, migration đã áp,
dữ liệu cũ nguyên vẹn (T7 còn đủ 517 đơn có điểm, 34.680 dòng chi tiết tiêu chí).

**Quay lui không cần migration ngược:** đặt `TC_THEO_QUY_TU = (9999, 1)` trong
`app/core/ky_tieu_chi.py` rồi phát hành lại — toàn hệ thống trở về chấm theo
tháng ngay, dữ liệu phiếu quý nằm im, cột mới vô hại.

**Lưu ý vận hành:** lúc phát hành đã có **87 công chức tự chấm cho tháng 9/2026**
theo luồng cũ. Vì T9 chính là tháng neo của quý III, các đơn đó trở thành phiếu
Quý 3 luôn, không phải nhập lại — nhưng họ điền khi đang nghĩ là "tháng 9", nên
cần nhắc rà lại cho đúng phạm vi cả quý.

Phần còn lại của công văn (cờ định tính hạ loại, trần "lãnh đạo không cao hơn đơn
vị", tỷ lệ HTXS, quy tắc công tác ≤ 1 tháng/quý, nhắc hạn ngày 23, xếp loại NĂM
từ 4 quý) chưa làm trong đợt này — xem
`docs/cong-van-21169/KE_HOACH_TIEU_CHI_CHUNG_THEO_QUY.md` mục 9.

### Mốc trước — `4aaa43e`

Nội dung: **KPI — điều chuyển nhân sự hàng loạt theo quyết định, bằng file Excel.**

Một quyết định điều động là MỘT sự kiện: một ngày hiệu lực, một danh sách người.
Nhưng giao diện bắt nhập như N sự kiện rời rạc — mở modal từng người. Hậu quả đo
được trên chính dữ liệu đợt điều động 2026: đợt 04/02 **bỏ quên trọn 62 người**,
đợt 03/7 nhập được 1/3, đợt 15/5 ngày hiệu lực rải ra 6 ngày vì nhập nhiều buổi,
và 4 người nhập nhầm đơn vị phải chuyển đi/chuyển lại sinh 8 bản ghi rác.

Đợt `dba30f9` (04/09) đã chặn được NGÀY sai — bỏ điền sẵn ngày hôm nay, bắt buộc
nhập, cảnh báo lệch quá 15 ngày. Nhưng không chặn được BỎ SÓT NGƯỜI, vì vẫn phải
nhập lẻ từng người. Đây là nửa còn lại.

Ba endpoint, cố ý tách rời — `/api/v1/admin/dieu-chuyen-hang-loat/`:
`mau-excel` (GET, sinh mẫu) · `xem-truoc` (POST, đọc + đối chiếu, KHÔNG ghi) ·
`ghi` (POST, cả đợt trong MỘT transaction). Trang `/admin/dieu-chuyen-hang-loat`.

**Mẫu 4 sheet, sheet nhập liệu để TRỐNG:**
`Nhap lieu` (Mã CC · Đơn vị đến dropdown · Ngày hiệu lực · Số QĐ tuỳ chọn) ·
`Huong dan` (cách điền + ví dụ) · `Danh sach cong chuc` (543 người còn hoạt động,
để copy mã CC sang) · `Ma don vi` (15 đơn vị).

Ví dụ đặt ở sheet hướng dẫn chứ KHÔNG trên sheet nhập — để trên sheet nhập thì sẽ
có lần quên xoá rồi nhập nhầm người mẫu vào thật.

**Khoá là Mã CC, không phải họ tên.** File theo dõi của TCCB chỉ có họ tên, và
khớp theo tên đã hỏng ở đợt 2026: 5 người không khớp vì DB gắn hậu tố năm sinh
("Nguyễn Viết Cường 1971"), 8/142 dòng trùng tên gốc, một ca phải tra bốn nguồn
mới tách được. Mã CC gõ sai thì hoặc không tìm thấy (báo lỗi to), hoặc trỏ sang
người khác — mà bảng xem trước dội lại HỌ TÊN + ĐƠN VỊ HIỆN TẠI nên nhìn là thấy.
Khác hẳn khớp theo tên: sai mà im lặng.

**Còn một dòng lỗi thì từ chối cả đợt.** Ghi một nửa rồi báo "59/62 thành công" là
đẩy việc dò tìm 3 dòng còn lại sang người dùng. Endpoint `ghi` đọc và đối chiếu
LẠI TỪ ĐẦU, không tin kết quả xem trước phía client.

Mỗi dòng một ngày hiệu lực riêng → một file xử lý được nhiều đợt cùng lúc, đúng
như file 2026 chứa cả 4 đợt.

Kèm một refactor: hệ quả dữ liệu khi đổi đơn vị (khoá đánh giá tháng cũ, xoá mềm
kê khai nháp, gỡ khỏi báo cáo chưa duyệt) tách từ `admin.transfer_user` ra
`app/core/dieu_chuyen.py`, dùng CHUNG cho cả hai luồng. Để mỗi bên một bản thì chỉ
cần sửa một bên là kê khai/xếp loại của người vừa chuyển bị xử lý khác nhau tuỳ
admin bấm nút nào.

Kiểm chứng trước khi phát hành: **13/13 test mới PASS** trên `kpi_haiquan_test`
(gồm ca then chốt — một dòng lỗi thì dòng hợp lệ cũng KHÔNG được ghi); chạy thử
đầu-cuối sinh mẫu → điền → xem trước → ghi → tải lại cùng file ra "bỏ qua 3, ghi 0"
(idempotent); regression 52 pass / 1 fail (`test_bao_cao_da_phe_duyet_bao_400` đỏ
SẴN từ trước, đã đối chứng trên code gốc); `tsc --noEmit` + `eslint` + `npm run build`
sạch. Sau triển khai: 8/8 dịch vụ health 200, ba endpoint mới trả 401 (có route,
đòi đăng nhập — đúng), `kpihaiquan.vn` 200.

> Ghi chú quy trình: mục "Hiện tại" trước đây ghi `13647f8`, nhưng prod thực tế đã
> đi tiếp tới `2bd8508` (lọc danh sách thí sinh ĐGNL) mà không ai cập nhật sổ —
> đúng loại lệch mà ghi chú 25/08 bên dưới đã cảnh báo. Nay `2bd8508` đã có hàng
> riêng trong bảng lịch sử.

### Mốc trước — `13647f8`

Nội dung: **ĐGNL — công cụ reset lượt thi cho quản trị đào tạo, có nhật ký.**

Khi có người đăng nhập nhầm tài khoản rồi làm bài ĐGNL, cách duy nhất để trả lượt
thi cho chủ tài khoản là sửa tay bằng SQL trên database đang phục vụ người dùng:
không ai kiểm soát phạm vi, không lưu vết ai sửa và vì sao, bản ghi cũ mất hẳn nếu
người sửa quên chụp lại. Đã xảy ra hai lần trong mười ngày — `20ZZ-0431` ngày
31/08 và `20ZZ-0005` ngày 10/09 (xem `docs/fix-reset-luot-thi/NHAT_KY_RESET.md`).
Gốc rễ không phải một lần sửa nhầm, mà là thiếu hẳn đường đi hợp lệ cho một
nghiệp vụ có thật.

Nay quản trị đào tạo bấm nút **Reset** ngay trên trang thống kê kỳ thi, hai mức:
`XOA_SACH` (về `CHUA_THI`, trả lại đủ lượt, kết quả người làm nhầm biến mất khỏi
báo cáo) và `MO_KHOA_LUOT` (giữ kết quả, chỉ gỡ cờ `da_xac_nhan`). Lý do là bắt
buộc; bảng `lms.lich_su_reset_thi` ghi ai reset · cho ai · vì sao · điểm và trạng
thái trước đó, kèm ảnh chụp NGUYÊN TRẠNG bản ghi `thi_sinh` và các lần vi phạm
trong `du_lieu_truoc` — xoá rồi vẫn dựng lại được. FK dùng `ON DELETE SET NULL`
chứ không CASCADE: nhật ký phải sống lâu hơn đối tượng nó ghi lại.

Cả hai mức đều xoá dòng `lms.phien_thi`; không xoá thì thiết bị của người làm
nhầm còn giữ token và nộp tiếp được vào bản ghi vừa reset. Các trường hợp mở khoá
vô nghĩa bị chặn bằng mã lỗi riêng thay vì im lặng không làm gì: chưa nộp bài
(`DGNL_051`), chưa hề bị khoá (`DGNL_052`), đã dùng hết lượt (`DGNL_053` — nói
thẳng là phải dùng Xoá sạch). Hai endpoint mới, chỉ admin:
`POST /api/v1/lms/ky-thi/{id}/thi-sinh/{cc_id}/reset` và
`GET /api/v1/lms/ky-thi/{id}/lich-su-reset`.

Kiểm chứng trước khi phát hành: **265/265 test LMS PASS** trên `kpi_haiquan_test`
(13 test riêng cho luồng này — hai mức reset, bốn nhánh từ chối, nhật ký ghi đủ,
lọc theo thí sinh, chặn CCT và công chức thường), migration lên → xuống → lên sạch
trên DB test, `tsc --noEmit` sạch. Migration chỉ THÊM một bảng mới, không sửa bảng
nào sẵn có.

> Ghi chú quy trình: `6c7270d` cắt từ `c53d843` (28/08), trong khi prod đã đi
> thêm 9 commit. Triển khai thẳng SHA gốc sẽ **lùi prod về 28/08** — mất bài tập
> PDF/Word, bảng điểm danh HKG và hai fix ngày hiệu lực điều chuyển. Đã rebase
> lên `prod` thành `13647f8` rồi mới phát hành. Rebase không xung đột: hai file
> trùng (`frontend/src/services/lms.ts`, `types/lms.ts`) đổi ở hunk khác nhau.
>
> Hai commit `c358641` (xem bài nộp Word khi chấm) và `914125d` (thiết kế lại
> chứng chỉ) trên nhánh `upload-pdf-dao-tao` **chưa** lên prod, đợt này không kéo theo.

### Mốc trước — `d15b850`

Nội dung: **LMS — bài tập thực hành nhận file PDF và Word, không chỉ video.**

Bài kiểm tra loại `THUC_HANH` trước đây được thiết kế riêng cho video: mặc định
`dinh_dang_cho_phep = "mp4,mov,webm"`, toàn bộ nhãn giao diện ghi "nộp video",
và màn chấm bài luôn dựng thẻ `<video>`. Cột `dinh_dang_cho_phep` vốn đã cho
phép gõ `pdf` từ `add_lms_bkt_thuc_hanh_20260422`, nhưng làm vậy thì giảng viên
mở bài nộp ra chỉ thấy khung đen — nên trên thực tế tính năng chưa dùng được.

Nay giảng viên chọn định dạng bằng nút bấm (📕 PDF · 📘 Word · 📄 PDF+Word ·
🎬 Video · 📎 Tất cả). Màn nộp bài và màn chấm bài hiển thị theo đúng loại file:
iframe cho PDF, trình phát cho video, ảnh cho ảnh, nút tải về cho tài liệu
Office. Học viên xem trước được bản PDF trước khi bấm nộp.

Endpoint mới `POST /bai-kiem-tra/{id}/nop-bai-thuc-hanh`; `/nop-video` giữ
nguyên làm bí danh (ẩn khỏi OpenAPI) để client đã phát hành không vỡ.

Kèm một lớp chống đổi đuôi file: đối chiếu chữ ký (magic bytes) ở đầu file
TRƯỚC khi ghi xuống đĩa, phủ pdf/doc/docx/xls/xlsx/ppt/pptx. Hai chỗ dễ chặn
nhầm đã xử lý — docx/xlsx/pptx thực chất là ZIP nên đối chiếu tiền tố `PK`;
`.doc` chấp nhận CẢ chữ ký OLE2 lẫn `{\rtf` vì Word vẫn lưu RTF dưới đuôi
`.doc`, chỉ nhận OLE2 sẽ loại oan bài nộp thật.

Kiểm chứng trước khi phát hành: 21/21 test `lms_service/tests/test_bai_kiem_tra.py`
PASS trên `kpi_haiquan_test` (11 test mới cho luồng nộp file), 11 test vitest cho
`lib/bai-nop-file.ts`, `tsc --noEmit` sạch. Không đụng dữ liệu production.

> Ghi chú quy trình: nhánh `upload-pdf-dao-tao` cắt từ nhánh làm việc dở
> `feature/kpi-mo-lai-tieu-chi-chung` nên mang theo 2 commit không liên quan —
> `85cbedf` (thêm `scripts/mo_lai_tieu_chi_chung.py`, script chạy tay, đã đối
> chứng không nơi nào import nên trơ lúc chạy) và `a828e89` (chỉ tài liệu). Đã
> báo và người dùng chọn phát hành cả 4 commit cùng lượt, nên truyền một SHA
> `d15b850` là đủ.
>
> Còn nợ: xem `.docx` ngay trong màn chấm bài. Trình duyệt không đọc được
> `.docx` (bản chất là ZIP chứa XML) nên hiện chỉ có nút tải về. Hướng đã chốt
> là dùng `docx-preview` dựng ở TRÌNH DUYỆT người chấm, KHÔNG chuyển sang PDF
> bằng LibreOffice ở máy chủ: `FileService.convert_to_pdf` gọi `subprocess.run`
> đồng bộ, chẹn event loop tới 60s mỗi file — không an toàn khi nhiều học viên
> nộp cùng lúc. File `.doc` nhị phân cũ thì không thư viện JS nào đọc được, giữ
> nguyên nút tải về.

### Mốc trước — `dba30f9`

Nội dung: **hai việc trong một lần phát hành.**

**1. HKG — bảng điểm danh chi tiết từng thành phần.** Tab Điểm danh trước chỉ có
6 ô số tổng hợp: ban tổ chức biết BAO NHIÊU người có mặt mà không biết là AI.
Nay 6 ô đó thành nút lọc cho một bảng liệt kê từng người — họ tên, mã công chức,
đơn vị, chức vụ, loại tham dự, trạng thái, giờ, hình thức, người chấm, lý do
vắng. Người **chưa** điểm danh vẫn có tên trong bảng. Chủ tọa/thư ký chấm tay
ngay trên từng dòng (endpoint `bam-tay` có từ đầu nhưng chưa có giao diện — nợ
ghi trong `HUONG_DAN_SU_DUNG_HKG.md` §18/§25, nay gỡ được). Thêm nút xuất Excel
làm bảng điểm danh lưu hồ sơ, có ghi nhật ký `EXPORT_DIEM_DANH`.

Hai endpoint mới, đều chỉ-đọc và chỉ ban tổ chức gọi được:
`GET /cuoc-hop/{id}/diem-danh/chi-tiet` và `.../diem-danh/xuat-excel`.

Kèm ba bản vá phát hiện khi làm: chấm tay không còn xoá mất ghi chú cũ khi gửi
payload không có `ghi_chu`; nhật ký `CHECKIN_MANUAL` ghi rõ từng người (trước
chỉ ghi tổng số, mà bảng `diem_danh` không có `updated_at` nên mất dấu vĩnh
viễn); hằng `HINH_THUC_VALUES` bổ sung `TU_DIEM_DANH` — giá trị chiếm 100% dữ
liệu thật nhưng trước đó khai thiếu cả ở máy chủ lẫn giao diện.

**2. KPI — sửa ngày hiệu lực điều chuyển** (`699cbc1` + `0cd7daa`): `ngay_hieu_luc`
trả về đúng ngày quyết định thay vì ngày nhập liệu, mốc chốt về cuối tháng M, và
bắt buộc nhập ngày hiệu lực khi điều chuyển thay vì điền sẵn ngày hôm nay.

> Ghi chú quy trình: nhánh HKG được tạo TỪ `feature/kpi-sua-ngay-dieu-chuyen`
> nên chứa sẵn 2 commit KPI. Đã báo và người dùng chọn phát hành cả hai cùng
> lượt, nên truyền một SHA `dba30f9` là đủ. Đã đối chứng
> `git log dba30f9..origin/prod` RỖNG trước khi chạy `trien_khai.sh`.
>
> Nhánh `feature/lms-reset-luot-thi` (1 commit, **có migration**) cố ý để lại
> cho đợt sau.
>
> Sửa luôn một lỗi của chính sổ này: mục "Hiện tại" trước đây ghi commit
> `81bb5b5` nhưng phần Nội dung lại tả tính năng Lịch công tác tuần/ngày của
> `97264ae` — hai phần lệch nhau, đúng loại lỗi mà ghi chú 25/08 bên dưới đã
> cảnh báo. Nội dung của `81bb5b5` nay nằm đúng ở hàng của nó trong bảng lịch sử.

### Mốc trước nữa — `2137a32`

Nội dung: **Chặn build/triển khai khi đang có người thi**. Sinh ra từ sự cố cùng
ngày 10:04–10:17: `npm run build` chạy trần đúng lúc 13 thí sinh đang ở phút thứ
30 của bài ĐGNL 45 phút, RAM 7,8GB cạn sạch trên máy **không có swap**, cả máy
đóng băng 12 phút — SSH không vào được, nginx gần như câm, OOM-killer bắn chết
next-server. Thêm `kiem_tra_ky_thi.sh` (chốt chặn) và `build_frontend.sh` (dùng
thay `npm run build`, nhốt build trong cgroup có trần RAM **và** trần swap).
`trien_khai.sh` gọi chốt trước cả `git checkout`.

Kèm theo, đã áp thẳng lên máy và **không nằm trong git**: swapfile 8GB +
`/etc/fstab`, và `/etc/sysctl.d/99-kpi-oom.conf` (`vm.swappiness=10`,
`vm.min_free_kbytes=131072`, `vm.watermark_scale_factor=100`).

### Mốc cũ hơn — `cc254be`

**Quy trình khôi phục file từ ảnh uploads**, kèm cảnh báo `/opt/kpi/scripts` nằm
ngoài `trien_khai.sh`. Trước đó là `e005660` (sửa mặc định uploads sai trong sao
lưu) và `b6f805c` (lịch sử phiên bản cho uploads bằng ảnh hardlink).

### Mốc cũ nhất — `8653f0e`

**ĐGNL — thư viện mẫu cấu trúc đề**. Tab "Mẫu cấu trúc đề" cho sửa
mẫu trực tiếp trên lưới (trước chỉ tạo được bằng cách lưu từ kỳ thi, không sửa
được), nhân bản, chặn trùng tên. Sửa cấu trúc đề của kỳ thi nay nạp sẵn dữ liệu
cũ vào form — trước đó sửa một lĩnh vực là xóa mất các lĩnh vực còn lại. Áp
dụng mẫu gộp về một transaction thay vì N request tuần tự. Nới khóa trạng thái:
cho sửa ở NHÁP/CHỜ DUYỆT, khi ĐANG MỞ chỉ chặn vị trí đã có thí sinh làm bài.
Hiện tồn kho ngân hàng câu hỏi ngay cạnh ô nhập số câu.

## Lịch sử triển khai

| Ngày | Commit | Ghi chú |
|---|---|---|
| 18/08/2026 | `19bea09` | Mốc đầu tiên khi tách môi trường |
| 19/08/2026 | `be0670b` | Lịch công tác G4 + migration `meeting_016`→`022` + di trú dữ liệu |
| 25/08/2026 | `8653f0e` | ĐGNL: thư viện mẫu cấu trúc đề, sửa cấu trúc trực tiếp, áp mẫu nguyên tử — không migration |
| 25/08/2026 | `40de07e` | LMS: sửa `POST /cau-hoi` trả 500 khi thêm câu vào bài kiểm tra đã có — không migration |
| 25/08/2026 | `cc254be` | Sao lưu: lịch sử phiên bản uploads bằng ảnh hardlink + quy trình khôi phục — không migration |
| 25/08/2026 | `2137a32` | Vận hành: chặn build/triển khai khi đang có người thi (sau sự cố OOM 10:04–10:17) — không migration |
| 25/08/2026 | `902e711` | Công cụ: `trien_khai.sh` tự gắn nhánh `prod` — chỉ script + tài liệu, không chạm code dịch vụ, không restart |
| 25/08/2026 | `e005660` | Backup: lịch sử phiên bản uploads (ảnh hardlink, giữ 60 bản) + sửa mặc định đường dẫn uploads đã chết. Cần cài tay vào `/opt/kpi/scripts/` — xem `scripts/INSTALL_CRON.md` |
| 25/08/2026 | `97264ae` | Lịch công tác: xem theo tuần và theo ngày, một ngày hiện chi tiết đầy đủ mọi cuộc họp — thuần frontend, không migration |
| 28/08/2026 | `81bb5b5` | ĐGNL: câu hỏi ôn tập hằng ngày qua chatbot Zalo — 2 endpoint công khai `/api/v1/lms/dgnl/cong-khai/*` (khoá `ZALO_BOT_API_KEY`), migration `lms_cau_hoi_hang_ngay_20260827` thêm bảng mới. Kèm script gắn nhãn công chức trên OA và báo cáo người chưa quan tâm OA |
| 28/08/2026 | `c53d843` | Ghi mốc prod `81bb5b5` vào sổ — chỉ tài liệu, không chạm code |
| 04/09/2026 | `dba30f9` | HKG: bảng điểm danh chi tiết từng thành phần + chấm tay + xuất Excel (2 endpoint chỉ-đọc mới, audit `EXPORT_DIEM_DANH`); kèm KPI: sửa ngày hiệu lực điều chuyển (`699cbc1`+`0cd7daa`) — **không migration** |
| 05/09/2026 | *(không phát hành code)* | **Di trú DỮ LIỆU** `lich_su_dieu_chuyen` theo QĐ điều động 2026: xóa 8 · sửa 77 · thêm 62 (`scripts/fix_ngay_dieu_chuyen_2026.py`). Kèm mở lại tiêu chí chung T7 cho `20ZZ-0529` (`scripts/mo_lai_tieu_chi_chung.py`). Chi tiết ở mục dưới |
| 08/09/2026 | `d15b850` | LMS: bài tập thực hành nhận file PDF/Word (endpoint `nop-bai-thuc-hanh`, `/nop-video` thành bí danh; đối chiếu chữ ký file chống đổi đuôi; giao diện chọn định dạng + xem theo loại file). Kèm `85cbedf` (script `mo_lai_tieu_chi_chung.py`, trơ lúc chạy) và `a828e89` (tài liệu) — **không migration** |
| 10/09/2026 | *(không phát hành code)* | **Sửa DỮ LIỆU**: reset lượt thi ĐGNL cho `20ZZ-0005` kỳ ĐGNL-THANG 8 - TA bằng SQL (xoá 2 lượt 6đ + 74đ, về `CHUA_THI`; xoá 3 vi phạm + 1 phiên thi). Snapshot và nhật ký ở `docs/fix-reset-luot-thi/` |
| 10/09/2026 | `13647f8` | ĐGNL: công cụ reset lượt thi cho quản trị đào tạo — 2 endpoint chỉ-admin, nút Reset + Nhật ký trên trang thống kê kỳ thi, migration `lms_reset_luot_thi_20260831` thêm bảng `lms.lich_su_reset_thi`. Rebase `6c7270d` lên `prod` trước khi phát hành (SHA gốc đã tụt sau prod 9 commit) |
| 10/09/2026 | `2bd8508` | ĐGNL: bộ lọc danh sách thí sinh trên trang thống kê kỳ thi — thuần frontend, không migration. **Phát hành nhưng khi đó chưa ghi sổ** |
| 13/09/2026 | `4aaa43e` | KPI: điều chuyển nhân sự hàng loạt theo QĐ bằng Excel — 3 endpoint (`mau-excel`/`xem-truoc`/`ghi`), mẫu 4 sheet, trang `/admin/dieu-chuyen-hang-loat`; tách `app/core/dieu_chuyen.py` dùng chung với điều chuyển lẻ — **không migration** |
| 18/09/2026 | `41058a3` | KPI: chấm tiêu chí chung theo QUÝ từ Q3/2026 theo CV 21169 — phiếu quý neo ở tháng cuối quý (`la_phieu_tc_quy`), 8 điểm đọc chuyển sang tháng neo, chặn lập mới báo cáo/phiếu THÁNG, ẩn kỳ tháng khỏi giao diện. **Migration `kpi_tc_theo_quy_20260918`** (chỉ thêm cột, không đụng dữ liệu) |
| 22/09/2026 | `6fef2e7` | KPI: báo cáo xếp loại THÁNG chuyển sang CHỈ XEM — chặn 5 endpoint ghi ở backend (trước đó chỉ ẩn tab, vẫn phê duyệt được qua API và khoá nhầm phiếu tiêu chí quý), mở lại đường tra cứu, thêm nút sửa điểm tiêu chí vào màn báo cáo QUÝ, sửa nhãn "Tháng" → "Quý" — **không migration** |
| 22/09/2026 | `9b49390` | KPI: bộ chọn kỳ Tháng 1–7 + Quý III + Quý IV ở `/danh-gia`, `/danh-gia-v2`, `/danh-gia/tu-cham-diem`; mặc định quý hiện hành; chế độ Quý hiện điểm quý lũy kế + bảng ba tháng; cờ `theo_dung_thang` cho 2 endpoint ĐỌC để xem lại số liệu tháng 7 (đường ghi không nhận cờ); tháng lịch sử ở trang tự chấm để CHỈ ĐỌC — **không migration** |
| 22/09/2026 | `11791c7` | KPI: sửa điểm quý HĐLĐ 111 bỏ sót tháng tự chấm (ca 20ZZ-0531: 62,7667 → 66,3833), tiêu chí quý không còn hiện 0/30 cho 97% người dùng, tab Tạm tính/Chính thức có tác dụng với điểm KPI quý; bỏ làm tròn khi tính; bỏ bảng chi tiết từng tháng — **không migration** |
| 29/09/2026 | `d8762c2` | KPI: **gỡ tính năng "kê khai lại tiêu chí đ cấp quý"** — thừa từ khi d/đ/e kê một lần cho cả quý; gỡ KHÔNG hồi tố (kỳ trước Q3/2026 vẫn áp) nên 0/55 lãnh đạo đổi điểm; dữ liệu 10 phiếu cũ giữ nguyên — **không migration** |
| 29/09/2026 | `60b8932` | KPI: xem **tổng hợp phiếu Mẫu 02 toàn Chi cục** (chỉ đọc) cho CCT/PCCT/TCCB/`can_view_all_units` — trang `/phieu-tong-hop` + xuất Excel + tải bản in của mọi CC; TDV vẫn chỉ đơn vị mình; quyền duyệt không đổi — **không migration** |
| 28/09/2026 | `67bda67` | KPI: lãnh đạo kê d/đ/e **một lần cho cả quý** (Mẫu 02B, CV 21169) từ Q3/2026 — phiếu neo ở tháng cuối quý, bỏ MIN ba tháng, chốt chặn `BIZ_008`, KHÔNG fallback về T7/T8; 0/55 lãnh đạo đổi điểm; **migration `kpi_dde_theo_quy_20260928`** (thêm 1 cột) + `ALTER TABLE danh_gia_dde OWNER TO kpi_user` chạy tay trước |
| 28/09/2026 | `08cf400` | KPI: kê khai có NGÀY THỰC HIỆN từ 16/9/2026 tính vào quý IV (640 bản của 131 công chức); chỉ phần a/b/c đi theo mốc, điểm tháng và d/đ/e giữ nguyên; bản thiếu ngày ở lại quý gốc — **không migration** |

> Ghi chú 25/08/2026: mục "Hiện tại" từng ghi `e005660` trong khi cây prod thực
> tế đã ở `cc254be` — sổ tụt sau thực tế 2 commit. Đã đối chiếu lại bằng
> `git -C /opt/kpi-prod rev-parse HEAD` và bổ sung các mốc còn thiếu. Kiểm tra
> nhanh bất cứ lúc nào: `git -C /opt/kpi-prod rev-parse --short HEAD`.
>
> Chú thích này trước nằm CHEN GIỮA bảng, cắt bảng làm đôi nên hai dòng
> `902e711` và `e005660` hiện ra thành văn bản thường, không phải hàng bảng.
> Đã chuyển xuống dưới bảng.

## Di trú dữ liệu 05/09/2026 — ngày hiệu lực điều chuyển

Không phát hành code (code đã ra cùng `dba30f9` ngày 04/09). Đây là **sửa nội
dung dữ liệu**, chạy tay có user duyệt từng bước — cố tình KHÔNG đóng thành
Alembic migration để không ai bị nó tự chạy lúc khởi động app mà không xem trước.

**Sao lưu trước khi ghi:** `/var/backup/truoc_ap_prod_20260905_0021.sql` (12 MB,
gồm `lich_su_dieu_chuyen`, `cong_chuc`, `danh_gia_thang`, `tieu_chi_chung_danh_gia`).

**Bước 1 — `scripts/fix_ngay_dieu_chuyen_2026.py --apply`**

| | |
|---|---|
| Xóa | 8 bản ghi (4 người × 2 dòng — vết "nhập → hoàn tác → nhập lại") |
| Sửa | 77 bản ghi: `ngay_hieu_luc` về ngày QĐ, `ly_do` → `"Đợt điều động <ngày>"` (chỉ khi đang rỗng/mặc định) |
| Thêm | 62 bản ghi đợt 04/02/2026 |
| Tổng | `lich_su_dieu_chuyen` 111 → **165** (151 DIEU_CHUYEN + 14 trạng thái) |

Đối chứng sau khi ghi: phân bố `2026-02-04 = 62 · 2026-05-15 = 75 · 2026-06-03 = 2
· 2026-07-03 = 3`; 0 công chức lệch giữa đơn vị hiện tại và đơn vị đến của QĐ mới
nhất. Còn đúng 1 bộ trùng cùng chiều — `20ZZ-0187` Nguyễn Đình Hiến, 2 dòng
HQCK-MC→HQCK-MC (đổi chức vụ trong cùng đơn vị, không nằm trong QĐ) — **cố ý
không đụng**.

**Bước 2 — `scripts/mo_lai_tieu_chi_chung.py --ma-cc 20ZZ-0529 --thang 7 --nam 2026 --apply`**

QĐ 03/7/2026 chuyển người này HQCK-MC → KSHQ nhưng chỉ được nhập 25/08, khi T7
đã `DA_PHE_DUYET` bởi PĐT đơn vị cũ. Đã trả T7 về `NHAP`, bỏ khóa, xóa dấu vết
phê duyệt của đơn vị cũ, dời `don_vi_id_snapshot` sang KSHQ; 10 dòng tiêu chí về
`NHAP` và giữ 20.00 điểm tự chấm. Các tháng 1, 4, 5, 6, 8 **không bị đụng**.

**Đối chứng cuối, bằng chính biểu thức `_don_vi_tai_thang_expr` của báo cáo**
(`scripts/doi_chung_don_vi_tai_thang.py`), so với ảnh chụp hiện trạng 31/08 trên
558 công chức × T1–T8/2026 — đổi **đúng 2 ca dự kiến, không có ca thứ ba**:

| Tháng | Mã CC | Trước | Sau | Vì sao đúng |
|---|---|---|---|---|
| T1 | `20ZZ-0303` | HQCK-MC | PTSTQ | QĐ 04/02 mới chuyển PTSTQ→MC; kê khai T1 cũng ghi PTSTQ |
| T7 | `20ZZ-0529` | HQCK-MC | KSHQ | QĐ 03/7 đã chuyển sang KSHQ |

**Còn phải làm tay trên giao diện** (không làm bằng SQL):
1. `20ZZ-0529` tự đánh giá tiêu chí chung T7 → gửi phê duyệt
2. Lãnh đạo KSHQ duyệt cấp 1 rồi cấp 2
3. Cả HQCK-MC và KSHQ bấm "cập nhật chi tiết từ dữ liệu" cho báo cáo xếp loại T7
   — hiện còn một dòng `chi_tiet_xep_loai` T7 xếp người này vào báo cáo HQCK-MC
   (trạng thái `NHAP`, tạo 28/08)

**Còn nợ:** `ly_do` của 139 bản ghi mới/vừa sửa đang là `"Đợt điều động <ngày>"`
— chưa có số quyết định. TCCB bổ sung sau qua `/admin/lich-su-dieu-chuyen`.

## Quy ước giữ nhánh khớp code đang chạy

Cây production là git worktree tại `/opt/kpi-prod`, **bám nhánh `prod`** — không
để ở trạng thái `detached HEAD`. Triển khai đúng cách:

```bash
cd /opt/kpi-prod
git fetch origin
git merge --ff-only <commit>      # hoặc: git branch -f prod <commit> && git checkout prod
git push origin prod
```

Sau đó đồng bộ `main` theo `prod` (chỉ fast-forward, không tạo commit trên `main`):

```bash
cd /root/kpi-haiquan && git branch -f main prod && git push origin main
```

Ngày 25/08/2026 đã xảy ra lệch: cây prod chạy `40de07e` ở `detached HEAD` trong
khi nhánh `prod` còn ở `73c994f`. Hậu quả nếu không phát hiện: lần
`git checkout prod` kế tiếp sẽ âm thầm quay lui, mất bản vá đang phục vụ người
dùng. Kiểm tra nhanh bất cứ lúc nào:

```bash
cd /opt/kpi-prod && git status -sb | head -1   # phải là "## prod...origin/prod", không có "HEAD (no branch)"
```
