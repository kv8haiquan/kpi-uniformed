"""
scripts/zalo_cho_duyet_template.py
===================================
Chờ Zalo duyệt một template ZNS, duyệt xong thì TỰ chuyển .env sang template đó.

Dùng cho cron (xem /etc/cron.d/zalo-cho-duyet-*), mỗi lần chạy làm đúng một
lượt kiểm rồi thoát:

    PENDING_REVIEW → không làm gì, lượt sau kiểm lại.
    REJECT / khác  → ghi log, tự gỡ file cron (cần người xem lại template).
    ENABLE         → đối chiếu bộ tham số, sao lưu .env, đổi ZALO_TPL_<X> và
                     ZALO_NOI_DUNG_TOI_DA_<X> (= maxLength template khai), chạy
                     `zalo_xem_template.py --doi-chieu` bằng .env MỚI:
                       khớp → restart zalo-worker + common-backend, gỡ cron;
                       lệch → trả .env về bản sao lưu, KHÔNG restart, gỡ cron.

Vì sao chỉ đổi .env mà không deploy: code phải lên prod TRƯỚC (cờ
ZALO_NOI_DUNG_TOI_DA_* mặc định 0 = không gửi noi_dung). Đổi ID template mà
code chưa biết noi_dung thì Zalo từ chối mọi tin — nên script kiểm điều đó
bằng --doi-chieu trước khi restart.

    cd /opt/kpi-prod/backend
    venv/bin/python scripts/zalo_cho_duyet_template.py \\
        --template-id 674545 --loai GIAY_MOI_HOP \\
        --env /opt/kpi-prod/backend/.env \\
        --cron-file /etc/cron.d/zalo-cho-duyet-674545 --ap-dung

Không có --ap-dung thì chỉ báo sẽ làm gì, không sửa gì (chạy thử an toàn).
Không gửi tin nào, không tốn phí. Bảng duy nhất có thể bị ghi là
common.zalo_token khi access_token hết hạn (cơ chế bình thường).
"""

from __future__ import annotations

import argparse
import asyncio
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, time
from pathlib import Path

import httpx

THU_MUC_BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(THU_MUC_BACKEND))

from shared.database import create_db_engine, create_session_factory  # noqa: E402

from common_service.config import settings  # noqa: E402
from common_service.services.zalo.templates import DANH_MUC_MAU, ThongTinGui  # noqa: E402
from common_service.services.zalo.token_store import lay_access_token  # noqa: E402

_URL_INFO = "https://business.openapi.zalo.me/template/info/v2"

# Dịch vụ phải nạp lại để ăn .env mới (worker gửi tin + API đọc cấu hình)
DICH_VU_NAP_LAI = ("zalo-worker", "common-backend")

# Mã thoát
OK, CHUA_DUYET, LOI, BI_TU_CHOI = 0, 0, 1, 2


def _log(thong_diep: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {thong_diep}", flush=True)


def _doi_so(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Chờ Zalo duyệt template rồi chuyển .env")
    p.add_argument("--template-id", required=True)
    p.add_argument("--loai", required=True, choices=sorted(DANH_MUC_MAU),
                   help="doi_tuong_type dùng template này, ví dụ GIAY_MOI_HOP")
    p.add_argument("--env", required=True, type=Path, help="Đường dẫn .env cần sửa")
    p.add_argument("--cron-file", type=Path, default=None,
                   help="File cron tự gỡ khi xong việc (duyệt/từ chối/lỗi cấu hình)")
    p.add_argument("--ap-dung", action="store_true",
                   help="Thật sự sửa .env + restart. Thiếu cờ này = chạy thử.")
    return p.parse_args(argv)


def _go_cron(a: argparse.Namespace, ly_do: str) -> None:
    if not a.cron_file:
        return
    if not a.ap_dung:
        _log(f"[chạy thử] sẽ gỡ {a.cron_file} ({ly_do})")
        return
    try:
        a.cron_file.unlink()
        _log(f"Đã gỡ cron {a.cron_file} ({ly_do})")
    except FileNotFoundError:
        pass


def _dat_bien(noi_dung_env: str, ten: str, gia_tri: str, chen_sau: str) -> str:
    """Đặt `ten=gia_tri`: thay dòng có sẵn, chưa có thì chèn ngay sau dòng `chen_sau`."""
    mau = re.compile(rf"^{re.escape(ten)}=.*$", re.MULTILINE)
    if mau.search(noi_dung_env):
        return mau.sub(f"{ten}={gia_tri}", noi_dung_env, count=1)
    mau_neo = re.compile(rf"^{re.escape(chen_sau)}=.*$", re.MULTILINE)
    m = mau_neo.search(noi_dung_env)
    if not m:
        return noi_dung_env.rstrip("\n") + f"\n{ten}={gia_tri}\n"
    return noi_dung_env[: m.end()] + f"\n{ten}={gia_tri}" + noi_dung_env[m.end():]


async def _lay_template(template_id: str) -> dict:
    engine = create_db_engine(settings.database_url)
    try:
        async with create_session_factory(engine)() as db:
            token = await lay_access_token(db)
    finally:
        await engine.dispose()
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(_URL_INFO, headers={"access_token": token},
                             params={"template_id": template_id})
        return r.json()


def _bo_tham_so_code(loai: str, gioi_han_noi_dung: int) -> set[str]:
    """Bộ tham số code sẽ gửi cho `loai` nếu bật noi_dung với giới hạn này."""
    mau = DANH_MUC_MAU[loai]
    if mau.khoa_noi_dung:
        setattr(settings, mau.khoa_noi_dung, gioi_han_noi_dung)
    tt = ThongTinGui(loai, "Nguyễn Văn A", date(2026, 1, 1), time(9, 0), None,
                     cuoc_hop_id="7279683b-49fb-446d-aa48-6e66f155f314",
                     tieu_de="Họp giao ban")
    return set(mau.tham_so(tt))


def main(argv: list[str]) -> int:
    a = _doi_so(argv)
    tid = a.template_id
    mau = DANH_MUC_MAU[a.loai]
    bien_tpl = mau.khoa_config.upper()
    bien_gioi_han = mau.khoa_noi_dung.upper() if mau.khoa_noi_dung else None

    # Settings đọc `.env` theo thư mục hiện hành (env_file=".env"), và bước
    # --doi-chieu chạy với cwd = backend/. Sửa một .env KHÁC thì --doi-chieu
    # kiểm nhầm file → chặn ngay.
    if a.env.resolve() != (THU_MUC_BACKEND / ".env").resolve():
        _log(f"❌ --env phải là {THU_MUC_BACKEND / '.env'} (file mà dịch vụ đọc).")
        return LOI

    env_cu = a.env.read_text(encoding="utf-8")
    if re.search(rf"^{bien_tpl}={re.escape(tid)}\s*$", env_cu, re.MULTILINE):
        _log(f"{bien_tpl} đã là {tid} — không còn việc gì.")
        _go_cron(a, "đã chuyển xong từ trước")
        return OK

    info = asyncio.run(_lay_template(tid))
    if info.get("error") != 0:
        # Lỗi mạng/token: KHÔNG gỡ cron, lượt sau thử lại
        _log(f"Không đọc được template {tid}: {info.get('message')} — lượt sau thử lại.")
        return LOI

    d = info.get("data") or {}
    trang_thai = d.get("status")
    if trang_thai == "PENDING_REVIEW":
        _log(f"[{tid}] {d.get('templateName')} — vẫn chờ duyệt.")
        return CHUA_DUYET
    if trang_thai != "ENABLE":
        _log(f"❌ [{tid}] trạng thái {trang_thai} — dừng theo dõi, cần người xem lại "
             f"template trên ZBS. .env KHÔNG đổi.")
        _go_cron(a, f"template {trang_thai}")
        return BI_TU_CHOI

    _log(f"✅ [{tid}] {d.get('templateName')} — ĐÃ DUYỆT.")

    # Đối chiếu bộ tham số trước khi đụng vào .env
    that = {p["name"]: p for p in (d.get("listParams") or [])}
    gioi_han = int((that.get("noi_dung") or {}).get("maxLength") or 0)
    if "noi_dung" in that and not bien_gioi_han:
        _log(f"❌ Template khai noi_dung nhưng code chưa hỗ trợ noi_dung cho {a.loai} "
             f"— cần deploy code trước. .env KHÔNG đổi.")
        _go_cron(a, "code chưa hỗ trợ")
        return LOI
    code = _bo_tham_so_code(a.loai, gioi_han)
    bat_buoc = {k for k, p in that.items() if p.get("require")}
    if code - set(that) or bat_buoc - code:
        _log(f"❌ Lệch tham số: code gửi {sorted(code)}, template khai {sorted(that)} "
             f"(bắt buộc {sorted(bat_buoc)}). .env KHÔNG đổi.")
        _go_cron(a, "lệch tham số")
        return LOI

    env_moi = _dat_bien(env_cu, bien_tpl, tid, chen_sau=bien_tpl)
    if bien_gioi_han:
        env_moi = _dat_bien(env_moi, bien_gioi_han, str(gioi_han), chen_sau=bien_tpl)

    if not a.ap_dung:
        _log(f"[chạy thử] sẽ đặt {bien_tpl}={tid}"
             + (f", {bien_gioi_han}={gioi_han}" if bien_gioi_han else "")
             + f" trong {a.env}, rồi restart {', '.join(DICH_VU_NAP_LAI)}.")
        _go_cron(a, "đã duyệt")
        return OK

    ban_luu = a.env.with_name(f"{a.env.name}.bak.{datetime.now():%Y%m%d-%H%M}-{tid}")
    shutil.copy2(a.env, ban_luu)
    # Ghi đè nội dung, giữ nguyên quyền file (.env đang là 600)
    a.env.write_text(env_moi, encoding="utf-8")
    _log(f"Đã sửa {a.env} (bản lưu {ban_luu.name}): {bien_tpl}={tid}"
         + (f", {bien_gioi_han}={gioi_han}" if bien_gioi_han else ""))

    # --doi-chieu chạy tiến trình MỚI để đọc .env vừa sửa
    kq = subprocess.run(
        [sys.executable, "scripts/zalo_xem_template.py", "--doi-chieu"],
        cwd=THU_MUC_BACKEND, capture_output=True, text=True, timeout=180,
    )
    for dong in (kq.stdout + kq.stderr).strip().splitlines():
        _log(f"  doi-chieu | {dong}")
    if kq.returncode != 0:
        shutil.copy2(ban_luu, a.env)
        _log("❌ --doi-chieu LỆCH → đã trả .env về bản lưu, KHÔNG restart.")
        _go_cron(a, "doi-chieu lệch")
        return LOI

    for dv in DICH_VU_NAP_LAI:
        r = subprocess.run(["pm2", "restart", dv, "--update-env"],
                           capture_output=True, text=True, timeout=120)
        _log(f"pm2 restart {dv}: {'OK' if r.returncode == 0 else 'LỖI ' + r.stderr.strip()[-200:]}")

    _log(f"✅ Xong: {a.loai} giờ dùng template {tid}.")
    _go_cron(a, "đã chuyển xong")
    return OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
