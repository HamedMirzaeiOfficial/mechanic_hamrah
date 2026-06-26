"""Excel import helpers for FinancialEntry: parse, validate, session staging, commit."""
from __future__ import annotations

import json
import re
from datetime import date as date_cls
from datetime import datetime as dt_cls
from io import BytesIO
from typing import Any

import jdatetime as basejdatetime
import pandas as pd
import xlsxwriter
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Q

from sdo.models import Project

from .models import FinancialAccount, FinancialEntry, FinancialTag

SESSION_IMPORT_KEY = "financial_entry_excel_import_pending_v2"
MAX_IMPORT_ROWS = 800
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

IMPORT_COLUMNS = [
    "project_id",
    "title",
    "entry_type",
    "official_type",
    "invoice_number",
    "amount",
    "date",
    "description",
    "label_ids",
    "account_id",
    "to_account_id",
    "pm_status",
    "admin_status",
    "admin_description",
]

HEADER_ALIASES: dict[str, str] = {
    "project_id": "project_id",
    "title": "title",
    "entry_type": "entry_type",
    "official_type": "official_type",
    "invoice_number": "invoice_number",
    "amount": "amount",
    "date": "date",
    "description": "description",
    "labels": "labels",
    "label_ids": "label_ids",
    "tags": "labels",
    "account_id": "account_id",
    "to_account_id": "to_account_id",
    "pm_status": "pm_status",
    "admin_status": "admin_status",
    "admin_description": "admin_description",
    "شناسه": "skip_id",
    "عنوان": "title",
    "نوع ورودی": "entry_type_display",
    "نوع رسمی/غیررسمی": "official_type_display",
    "شماره فاکتور": "invoice_number",
    "مبلغ (ریال)": "amount",
    "تاریخ": "date",
    "توضیحات": "description",
    "تگ‌ها": "labels",
    "وضعیت مدیر پروژه": "pm_status_display",
    "وضعیت مدیر کل": "admin_status_display",
    "توضیحات ادمین": "admin_description",
}

FIELD_CHOICES_HELP = {
    "entry_type": [
        ("income", "درآمد"),
        ("expense", "هزینه"),
        ("transfer", "انتقال (نیاز به account_id و to_account_id)"),
    ],
    "official_type": [
        ("official", "رسمی (پیش‌فرض)"),
        ("unofficial", "غیر رسمی"),
    ],
    "pm_status": [
        ("open", "باز (پیش‌فرض)"),
        ("pending", "در حال بررسی"),
        ("approved", "تایید"),
        ("rejected", "عدم تایید"),
    ],
    "admin_status": [
        ("open", "باز (پیش‌فرض)"),
        ("pending", "در حال بررسی"),
        ("approved", "تایید"),
        ("rejected", "عدم تایید"),
    ],
}

ENTRY_TYPE_FROM_FA = {"درآمد": "income", "هزینه": "expense", "انتقال": "transfer"}
OFFICIAL_FROM_FA = {"رسمی": "official", "غیر رسمی": "unofficial", "غیررسمی": "unofficial"}
STATUS_FROM_FA = {
    "تایید": "approved",
    "عدم تایید": "rejected",
    "باز": "open",
    "در حال بررسی": "pending",
}


def _snake_header(s: str) -> str:
    s = str(s).strip()
    if s.startswith("\ufeff"):
        s = s[1:]
    s = s.replace("‌", "").strip()
    s = s.lower().replace(" ", "_").replace("-", "_")
    return re.sub(r"_+", "_", s).strip("_")


def _map_header(cell: Any) -> str | None:
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        return None
    raw = str(cell).strip()
    if raw.startswith("\ufeff"):
        raw = raw[1:].strip()
    if not raw:
        return None
    if raw in HEADER_ALIASES:
        return HEADER_ALIASES[raw]
    snake = _snake_header(raw)
    return HEADER_ALIASES.get(raw) or HEADER_ALIASES.get(snake) or snake


def _projects_qs(user):
    user_org = getattr(user, "org", None)
    if not user_org and not user.is_superuser:
        return Project.objects.none()
    if user.is_superuser:
        if user_org:
            return Project.objects.filter(created_by__org=user_org)
        return Project.objects.all()
   
    if getattr(user, "is_content_creator", False):
        return Project.objects.filter(created_by__org=user_org)
    if getattr(user, "is_main_manager", False):
        return Project.objects.filter(created_by__org=user_org)

    is_pm = Project.objects.filter(created_by=user).exists()
    if is_pm:
        return Project.objects.filter(
            Q(created_by=user, created_by__org=user_org)
            | Q(invited_users=user, created_by__org=user_org)
        ).distinct()

    return Project.objects.filter(invited_users=user, created_by__org=user_org).distinct()


def _accounts_qs(user):
    from .access import get_accounts_queryset

    return get_accounts_queryset(user)


def _tags_qs(user):
    from .access import get_financial_tags_queryset

    return get_financial_tags_queryset(user)


def _cell_str(val: Any) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    if isinstance(val, float) and val == int(val):
        val = int(val)
    if hasattr(val, "item") and not isinstance(val, bool):
        try:
            val = val.item()
            if isinstance(val, float) and val == int(val):
                val = int(val)
        except Exception:  # noqa: BLE001
            pass
    return str(val).strip()


def _cell_int(val: Any) -> int | None:
    """Parse integer amounts; strips thousand separators (not for comma-separated ID lists)."""
    s = _cell_str(val)
    if not s:
        return None
    s = s.replace(",", "").replace("،", "").strip()
    if not s:
        return None
    try:
        if "." in s:
            return int(float(s))
        return int(s)
    except (ValueError, TypeError):
        return None


def _parse_single_id(val: Any) -> int | None:
    """Parse one numeric ID from a single token (no comma-separated lists)."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if val == int(val):
            return int(val)
        return None
    s = _cell_str(val)
    if not s or "," in s or "،" in s:
        return None
    try:
        if "." in s:
            f = float(s)
            return int(f) if f == int(f) else None
        return int(s)
    except (ValueError, TypeError):
        return None


def _label_id_tokens_from_cell(cell: Any) -> list[str]:
    """Split label_ids cell into tokens; never merge '1,2' into 12."""
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        return []
    if isinstance(cell, bool):
        return []
    if isinstance(cell, int):
        return [str(cell)]
    if isinstance(cell, float):
        if cell == int(cell):
            return [str(int(cell))]
        return []
    s = _cell_str(cell)
    if not s:
        return []
    if any(sep in s for sep in (",", "،", ";", "|", "\n")):
        return _split_labels(s)
    return [s]


def _parse_jalali_date(val: Any) -> date_cls | None:
    s = _cell_str(val)
    if not s:
        return None
    s = s.replace("-", "/")
    parts = s.split("/")
    if len(parts) != 3:
        return None
    try:
        y, m, d = (int(parts[0]), int(parts[1]), int(parts[2]))
        return basejdatetime.date(y, m, d).togregorian()
    except (ValueError, TypeError, Exception):
        return None


def _parse_date_field(val: Any) -> date_cls | None:
    """Accept Jalali YYYY/MM/DD text, or Excel native date/datetime (Gregorian)."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, pd.Timestamp):
        try:
            return val.date()
        except (ValueError, AttributeError):
            return None
    if isinstance(val, dt_cls):
        return val.date()
    if isinstance(val, date_cls):
        mod = type(val).__module__
        if mod == "jdatetime":
            try:
                return val.togregorian()
            except Exception:  # noqa: BLE001
                return None
        return val
    return _parse_jalali_date(val)


def _normalize_entry_type(raw: Any, display: Any) -> str | None:
    s = (_cell_str(raw) or _cell_str(display)).lower()
    if not s:
        return None
    if s in ("income", "expense", "transfer"):
        return s
    disp = _cell_str(display).strip()
    return ENTRY_TYPE_FROM_FA.get(disp)


def _normalize_official_type(raw: Any, display: Any) -> str | None:
    s = (_cell_str(raw) or _cell_str(display)).lower()
    if not s:
        return "official"
    if s in ("official", "unofficial"):
        return s
    disp = _cell_str(display).strip()
    return OFFICIAL_FROM_FA.get(disp, "official")


def _normalize_pm_admin(val: Any, display: Any, allowed: set[str], default: str) -> str:
    s = (_cell_str(val) or _cell_str(display)).lower()
    if not s and not _cell_str(display):
        return default
    if s in allowed:
        return s
    disp = _cell_str(display).strip()
    return STATUS_FROM_FA.get(disp, default)


def _split_labels(s: str) -> list[str]:
    if not s:
        return []
    for sep in [",", "،", ";", "|", "\n"]:
        s = s.replace(sep, ",")
    return [p.strip() for p in s.split(",") if p.strip()]


def _resolve_tags(user, labels_cell: str, label_ids_cell: Any) -> tuple[list[int] | None, list[str]]:
    errors: list[str] = []
    ids: set[int] = set()
    for chunk in _label_id_tokens_from_cell(label_ids_cell):
        n = _parse_single_id(chunk)
        if n is None:
            errors.append(f"شناسه تگ نامعتبر: {chunk}")
        else:
            ids.add(n)
    titles = _split_labels(_cell_str(labels_cell))
    tag_qs = _tags_qs(user)
    for title in titles:
        tag = tag_qs.filter(title__iexact=title).first()
        if not tag:
            errors.append(f"تگ یافت نشد: {title}")
        else:
            ids.add(tag.pk)
    if errors:
        return None, errors
    if not ids:
        return None, ["حداقل یک تگ (ستون labels یا label_ids) لازم است"]
    found = set(tag_qs.filter(pk__in=ids).values_list("pk", flat=True))
    missing = ids - found
    if missing:
        return None, [f"تگ‌های نامعتبر یا خارج از دسترس: {sorted(missing)}"]
    return sorted(ids), []


def _resolve_account_id(user, acc_id: Any, field_label: str, required: bool = False) -> tuple[int | None, list[str]]:
    qs = _accounts_qs(user)
    if acc_id is None or (isinstance(acc_id, float) and pd.isna(acc_id)):
        if required:
            return None, [f"{field_label}: account_id الزامی است"]
        return None, []
    pk = _cell_int(acc_id)
    if pk is None:
        return None, [f"{field_label}: شناسه حساب نامعتبر است"]
    if not qs.filter(pk=pk).exists():
        return None, [f"{field_label}: حساب با شناسه {pk} یافت نشد یا مجاز نیست"]
    return pk, []


def _resolve_project_id(user, pid: Any) -> tuple[Project | None, list[str]]:
    qs = _projects_qs(user)
    if pid is None or (isinstance(pid, float) and pd.isna(pid)):
        return None, ["ستون project_id الزامی است"]
    pk = _cell_int(pid)
    if pk is None:
        return None, ["شناسه پروژه نامعتبر است"]
    p = qs.filter(pk=pk).first()
    if not p:
        return None, [f"پروژه با شناسه {pk} یافت نشد یا مجاز نیست"]
    return p, []


def _row_dict(series: pd.Series, col_map: dict[str, str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for raw_col, val in series.items():
        key = col_map.get(str(raw_col).strip())
        if not key or key == "skip_id":
            continue
        if isinstance(val, float) and pd.isna(val):
            continue
        if isinstance(val, str) and not val.strip():
            continue
        out[key] = val
    return out


def _validate_row(user, row: dict[str, Any], excel_row: int) -> tuple[dict[str, Any] | None, list[str], dict[str, Any]]:
    """Returns (jsonable_payload, errors, display_cells)."""
    errs: list[str] = []
    display: dict[str, Any] = dict(row)

    project, e = _resolve_project_id(user, row.get("project_id"))
    errs.extend(e)
    title = _cell_str(row.get("title", ""))
    if not title:
        errs.append("عنوان خالی است")
    entry_type = _normalize_entry_type(row.get("entry_type"), row.get("entry_type_display"))
    if not entry_type:
        errs.append("نوع ورودی نامعتبر است (income/expense/transfer یا متن فارسی)")
    official_type = _normalize_official_type(row.get("official_type"), row.get("official_type_display"))
    amount = _cell_int(row.get("amount"))
    if amount is None or amount <= 0:
        errs.append("مبلغ باید عدد صحیح بزرگ‌تر از صفر باشد")
    gdate = _parse_date_field(row.get("date"))
    if not gdate:
        errs.append("تاریخ نامعتبر است (شمسی YYYY/MM/DD یا تاریخ میلادی سلول اکسل)")

    label_ids, le = _resolve_tags(user, _cell_str(row.get("labels", "")), row.get("label_ids"))
    errs.extend(le)

    is_transfer = entry_type == "transfer"
    account_id, ae = _resolve_account_id(
        user, row.get("account_id"), "از حساب", required=is_transfer
    )
    errs.extend(ae)
    if is_transfer:
        to_id, te = _resolve_account_id(user, row.get("to_account_id"), "به حساب", required=True)
        errs.extend(te)
        if account_id and to_id and account_id == to_id:
            errs.append("حساب مبدا و مقصد نباید یکی باشند")
    else:
        to_id = None

    pm_status = _normalize_pm_admin(
        row.get("pm_status"), row.get("pm_status_display"), {"approved", "rejected", "open", "pending"}, "open"
    )
    admin_status = _normalize_pm_admin(
        row.get("admin_status"),
        row.get("admin_status_display"),
        {"approved", "rejected", "open", "pending"},
        "open",
    )

    invoice_number = _cell_str(row.get("invoice_number", "")) or None
    description = _cell_str(row.get("description", "")) or None
    admin_description = _cell_str(row.get("admin_description", "")) or None

    if errs or not project or not label_ids or not gdate or amount is None or not entry_type:
        return None, errs, display

    payload = {
        "project_id": project.pk,
        "title": title[:225],
        "entry_type": entry_type,
        "official_type": official_type or "official",
        "invoice_number": invoice_number,
        "amount": int(amount),
        "date_iso": gdate.isoformat(),
        "description": description,
        "label_ids": label_ids,
        "account_id": account_id,
        "to_account_id": to_id,
        "pm_status": pm_status,
        "admin_status": admin_status,
        "admin_description": admin_description,
    }
    return payload, [], display


def parse_uploaded_excel(content: bytes, user) -> dict[str, Any]:
    try:
        df = pd.read_excel(BytesIO(content), header=0, engine="openpyxl")
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"خواندن اکسل ناموفق بود: {exc}") from exc
    if df.empty:
        raise ValueError("فایل خالی است یا فقط سربرگ دارد.")
    if len(df) > MAX_IMPORT_ROWS:
        raise ValueError(f"حداکثر {MAX_IMPORT_ROWS} سطر مجاز است.")

    col_map: dict[str, str] = {}
    for c in df.columns:
        mapped = _map_header(c)
        if mapped and mapped != "skip_id":
            col_map[str(c).strip()] = mapped

    mapped_vals = set(col_map.values())
    if "project_id" not in mapped_vals:
        raise ValueError("ستون project_id در فایل یافت نشد.")
    have = mapped_vals
    if "title" not in have:
        raise ValueError("ستون title (یا «عنوان») یافت نشد.")
    if "amount" not in have:
        raise ValueError("ستون amount (یا «مبلغ (ریال)») یافت نشد.")
    if "date" not in have:
        raise ValueError("ستون date (یا «تاریخ») یافت نشد.")
    if "entry_type" not in have and "entry_type_display" not in have:
        raise ValueError("ستون entry_type یا «نوع ورودی» یافت نشد.")

    rows_out: list[dict[str, Any]] = []
    valid_payloads: list[dict[str, Any]] = []
    for idx, series in df.iterrows():
        excel_row = int(idx) + 2
        raw = _row_dict(series, col_map)
        if not any(v not in (None, "", []) for v in raw.values()):
            continue
        payload, errs, display = _validate_row(user, raw, excel_row)
        rows_out.append(
            {
                "excel_row": excel_row,
                "ok": not errs,
                "errors": errs,
                "display": display,
                "payload": payload,
            }
        )
        if payload:
            valid_payloads.append(payload)

    if not rows_out:
        raise ValueError("هیچ سطر داده‌ای برای پردازش نبود.")

    all_valid = all(r["ok"] for r in rows_out)
    return {
        "rows": rows_out,
        "all_valid": all_valid,
        "valid_count": sum(1 for r in rows_out if r["ok"]),
        "error_count": sum(1 for r in rows_out if not r["ok"]),
        "payloads": valid_payloads if all_valid else [],
    }


def store_payloads_in_session(request, payloads: list[dict[str, Any]]) -> None:
    request.session[SESSION_IMPORT_KEY] = json.dumps(payloads, ensure_ascii=False)
    request.session.modified = True


def clear_import_session(request) -> None:
    if SESSION_IMPORT_KEY in request.session:
        del request.session[SESSION_IMPORT_KEY]
        request.session.modified = True


def get_pending_payloads(request) -> list[dict[str, Any]] | None:
    raw = request.session.get(SESSION_IMPORT_KEY)
    if not raw:
        return None
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        return None
    return None


def _quick_revalidate_payload(user, p: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    if not _projects_qs(user).filter(pk=p["project_id"]).exists():
        errs.append("پروژه دیگر در دسترس نیست")
    tag_qs = _tags_qs(user)
    lids = p.get("label_ids") or []
    if not lids:
        errs.append("بدون تگ")
    elif tag_qs.filter(pk__in=lids).count() != len(set(lids)):
        errs.append("برخی تگ‌ها نامعتبر یا خارج از دسترس هستند")
    acc_qs = _accounts_qs(user)
    if p.get("account_id") and not acc_qs.filter(pk=p["account_id"]).exists():
        errs.append("حساب مبدا نامعتبر است")
    if p.get("to_account_id") and not acc_qs.filter(pk=p["to_account_id"]).exists():
        errs.append("حساب مقصد نامعتبر است")
    try:
        date_cls.fromisoformat(p["date_iso"])
    except (TypeError, ValueError):
        errs.append("تاریخ ذخیره‌شده نامعتبر است")
    et = p.get("entry_type")
    if et == "transfer":
        if not p.get("account_id") or not p.get("to_account_id"):
            errs.append("برای انتقال هر دو حساب مبدا و مقصد لازم است")
        elif p["account_id"] == p["to_account_id"]:
            errs.append("حساب مبدا و مقصد نباید یکسان باشند")
    return errs


def _payload_to_instance(user, p: dict[str, Any]) -> FinancialEntry:
    gdate = date_cls.fromisoformat(p["date_iso"])
    project = Project.objects.select_related("created_by").get(pk=p["project_id"])
    pm_user = project.created_by
    entry = FinancialEntry(
        project_id=p["project_id"],
        title=p["title"],
        entry_type=p["entry_type"],
        official_type=p.get("official_type") or "official",
        invoice_number=p.get("invoice_number"),
        amount=p["amount"],
        date=gdate,
        description=p.get("description"),
        created_by=user,
        project_manager=pm_user,
        awaiting_approval_user=pm_user,
        pm_status=p.get("pm_status") or "open",
        admin_status=p.get("admin_status") or "open",
        admin_description=p.get("admin_description"),
        account_id=p.get("account_id"),
        to_account_id=p.get("to_account_id"),
    )
    return entry


def commit_financial_entries_from_session(request) -> tuple[int, list[str]]:
    payloads = get_pending_payloads(request)
    if not payloads:
        return 0, ["داده‌ای برای ثبت در نشست مرورگر نیست؛ دوباره فایل را بارگذاری کنید."]
    user = request.user
    errors: list[str] = []
    n = 0
    try:
        with transaction.atomic():
            for i, p in enumerate(payloads, start=1):
                row_errs = _quick_revalidate_payload(user, p)
                if row_errs:
                    raise ValueError(f"سطر {i} قبل از ثبت: {'؛ '.join(row_errs)}")
                entry = _payload_to_instance(user, p)
                entry.save()
                entry.labels.set(p["label_ids"])
                n += 1
    except ValueError as ve:
        errors.append(str(ve))
        return 0, errors
    except Exception as exc:  # noqa: BLE001
        errors.append(f"خطا در ذخیره: {exc}")
        return 0, errors
    clear_import_session(request)
    return n, []


def build_import_reference_context(user) -> dict[str, Any]:
    """Lookup tables for the upload page (IDs the user may put in Excel)."""
    projects = []
    for p in _projects_qs(user).select_related("created_by").order_by("title")[:80]:
        cb = p.created_by
        projects.append(
            {
                "id": p.pk,
                "title": p.title or "",
                "manager_id": cb.pk if cb else None,
                "manager_name": (cb.get_full_name() or cb.username) if cb else "—",
            }
        )
    accounts = [
        {"id": a.pk, "title": a.title}
        for a in _accounts_qs(user).order_by("title")[:80]
    ]
    tags = [{"id": t.pk, "title": t.title} for t in _tags_qs(user).order_by("title")[:80]]
    return {
        "import_projects": projects,
        "import_accounts": accounts,
        "import_tags": tags,
        "import_field_choices": FIELD_CHOICES_HELP,
        "import_columns": IMPORT_COLUMNS,
    }


def _example_rows_for_template(user) -> list[list[Any]]:
    tags = list(_tags_qs(user).order_by("pk")[:2])
    projects = list(_projects_qs(user).order_by("pk")[:1])
    accounts = list(_accounts_qs(user).order_by("pk")[:2])
    if not projects or not tags:
        return []
    p = projects[0]
    today = basejdatetime.date.today()
    date_str = f"{today.year}/{today.month:02d}/{today.day:02d}"
    label_ids = ",".join(str(t.pk) for t in tags)
    rows: list[list[Any]] = [
        [
            p.pk,
            "مثال: درآمد پروژه",
            "income",
            "official",
            "",
            50_000_000,
            date_str,
            "توضیح نمونه",
            label_ids,
            accounts[0].pk if accounts else "",
            "",
            "open",
            "open",
            "",
        ],
    ]
    if len(accounts) >= 2:
        rows.append(
            [
                p.pk,
                "مثال: انتقال بین حساب‌ها",
                "transfer",
                "official",
                "",
                10_000_000,
                date_str,
                "",
                label_ids,
                accounts[0].pk,
                accounts[1].pk,
                "open",
                "open",
                "",
            ]
        )
    else:
        rows.append(
            [
                p.pk,
                "مثال: هزینه پروژه",
                "expense",
                "official",
                "",
                2_000_000,
                date_str,
                "",
                label_ids,
                accounts[0].pk if accounts else "",
                "",
                "open",
                "open",
                "",
            ]
        )
    return rows


_COLUMN_HINTS = {
    "project_id": "الزامی — از جدول پروژه‌ها در صفحه",
    "title": "الزامی",
    "entry_type": "الزامی: income | expense | transfer",
    "official_type": "اختیاری: official (پیش‌فرض) | unofficial",
    "invoice_number": "اختیاری",
    "amount": "الزامی — ریال",
    "date": "الزامی — شمسی YYYY/MM/DD",
    "description": "اختیاری",
    "label_ids": "الزامی — شناسه تگ‌ها با ویرگول، مثلاً 1,2",
    "account_id": "اختیاری؛ برای transfer الزامی",
    "to_account_id": "فقط برای transfer",
    "pm_status": "اختیاری — open/pending/approved/rejected",
    "admin_status": "اختیاری — open/pending/approved/rejected",
    "admin_description": "اختیاری",
}


def build_import_template_response(user) -> HttpResponse:
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output, {"in_memory": True})
    ws = workbook.add_worksheet("entries")
    ws_help = workbook.add_worksheet("help")
    bold = workbook.add_format({"bold": True})
    note = workbook.add_format({"italic": True, "font_color": "#64748b"})
    headers = IMPORT_COLUMNS
    example_rows = _example_rows_for_template(user)
    for col, h in enumerate(headers):
        ws.write(0, col, h, bold)
    for row_idx, row in enumerate(example_rows, start=1):
        for col, val in enumerate(row):
            if val != "":
                ws.write(row_idx, col, val)
    if not example_rows:
        ws.write(
            1,
            0,
            "شناسه‌های پروژه/تگ را از صفحهٔ ورود اکسل ببینید و سطر نمونه اضافه کنید",
            note,
        )
    ws_help.write(0, 0, "ستون", bold)
    ws_help.write(0, 1, "توضیح", bold)
    for i, h in enumerate(headers):
        ws_help.write(i + 1, 0, h)
        ws_help.write(i + 1, 1, _COLUMN_HINTS.get(h, ""))
    ws_help.write(len(headers) + 2, 0, "توجه", bold)
    ws_help.write(
        len(headers) + 2,
        1,
        "مدیر پروژه و کاربر در انتظار تایید خودکار از روی project_id تنظیم می‌شوند.",
    )
    workbook.close()
    resp = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    stamp = timezone.now().strftime("%Y-%m-%d_%H%M")
    resp["Content-Disposition"] = f'attachment; filename="financial_entry_import_template_{stamp}.xlsx"'
    return resp
