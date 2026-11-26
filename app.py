import os
import json
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import plotly.express as px
from datetime import datetime, timedelta

# محاولة استيراد مكتبات الربط الحي (Supabase + .env)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

try:
    from supabase import create_client
    SUPABASE_AVAILABLE = True
except Exception:
    SUPABASE_AVAILABLE = False

# ==============================================================================
# 1. إعدادات الصفحة والهوية البصرية (خط Cairo + تصميم طبي حديث)
# ==============================================================================
st.set_page_config(
    page_title="رادار سند | نظام الإنذار المبكر بالأوبئة",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    html, body, [class*="css"], .stApp, button, input, select, textarea {
        font-family: 'Cairo', sans-serif !important;
    }
    .stApp {
        direction: rtl;
        text-align: right;
        background-color: #F1F5F9;
    }
    h1, h2, h3, h4, p, div, span, label, li {
        text-align: right;
    }
    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 2rem;
        max-width: 96%;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0F293A 0%, #1B4965 60%, #2D6A8E 100%);
        color: #FFFFFF;
        padding: 18px 24px;
        border-radius: 14px;
        margin-bottom: 16px;
        box-shadow: 0 6px 18px rgba(15, 41, 58, 0.18);
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 800;
        margin: 0;
        color: #FFFFFF !important;
    }
    .hero-sub {
        font-size: 0.9rem;
        color: #CBD5E1 !important;
        margin: 4px 0 0 0;
    }
    .hero-badges {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
    }
    .badge-live {
        background: rgba(16, 185, 129, 0.22);
        border: 1px solid #34D399;
        color: #A7F3D0 !important;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .badge-demo {
        background: rgba(245, 158, 11, 0.22);
        border: 1px solid #FBBF24;
        color: #FDE68A !important;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .badge-acc {
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.3);
        color: #FFFFFF !important;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .kpi-card {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 15px 18px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
        border-right: 5px solid #1B4965;
        margin-bottom: 8px;
    }
    .kpi-card.red { border-right-color: #DC2626; }
    .kpi-card.orange { border-right-color: #EA580C; }
    .kpi-card.teal { border-right-color: #0D9488; }
    .kpi-label { font-size: 0.84rem; color: #64748B; font-weight: 600; margin-bottom: 4px; }
    .kpi-value { font-size: 1.85rem; font-weight: 800; color: #0F172A; line-height: 1.1; }
    .kpi-sub { font-size: 0.75rem; color: #94A3B8; margin-top: 4px; }
    .alert-card {
        background: #FFFFFF;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 8px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
        border-right: 5px solid #DC2626;
    }
    .alert-card.orange { border-right-color: #F59E0B; }
    .alert-title { font-weight: 800; font-size: 0.95rem; color: #0F172A; margin-bottom: 4px; }
    .alert-meta { font-size: 0.83rem; color: #334155; margin-bottom: 4px; }
    .alert-reason { font-size: 0.78rem; color: #64748B; }
    .status-pill {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        margin-top: 6px;
        background: #E2E8F0;
        color: #334155;
    }
    .status-pill.confirmed { background: #DCFCE7; color: #166534; }
    .status-pill.verified  { background: #DBEAFE; color: #1E40AF; }
    .status-pill.false     { background: #FEE2E2; color: #991B1B; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #FFFFFF;
        padding: 6px 8px;
        border-radius: 12px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.05);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 700;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1B4965 !important;
        color: #FFFFFF !important;
    }
    .rumor-box {
        background: #FFFBEB;
        border: 1px solid #FCD34D;
        border-right: 5px solid #D97706;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 10px;
        color: #78350F;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. قواميس الإحداثيات الاحتياطية وأسماء الأمراض بالعربي
# ==============================================================================
FALLBACK_COORDS = {
    "YE1520": (13.6350, 44.0750),         # التعزية (الحوبان) - تعز
    "YE1517": (13.5750, 44.0000),         # المظفر (دقيران / بير باشا) - تعز
    "YE1519": (13.5850, 44.0450),         # صالة - تعز
    "YE1518": (13.5800, 44.0150),         # القاهرة - تعز
    "YE1514": (13.2140, 44.1260),         # الشمايتين (التربة) - تعز
    "YE1505": (13.3160, 43.2500),         # المخاء - تعز
    "YE1310": (15.4200, 44.2600),         # بني الحارث (سعوان / الروضة) - أمانة العاصمة
    "YE1305": (15.3000, 44.2050),         # السبعين (حدة / الأصبحي) - أمانة العاصمة
    "YE1307": (15.3540, 44.2060),         # التحرير - أمانة العاصمة
    "YE1308": (15.3700, 44.1750),         # معين (مذبح) - أمانة العاصمة
    "YE1309": (15.3900, 44.2100),         # الثورة (الحصبة) - أمانة العاصمة
    "YE1302": (15.3650, 44.2300),         # شعوب - أمانة العاصمة
    "YE2919": (15.9880, 43.9430),         # خمر - عمران
    "YE1810": (15.0580, 43.2850),         # باجل - الحديدة
    "YE1819": (13.9330, 43.4830),         # حيس - الحديدة
    "YE1801": (15.7360, 43.0050),         # الزهرة - الحديدة
    "YE1823": (14.8020, 42.9540),         # الحالي - الحديدة
    "YE2402": (12.8850, 44.9800),         # الشيخ عثمان - عدن
    "YE2407": (12.7800, 45.0360),         # صيرة (كريتر) - عدن
    "YE2406": (12.7900, 45.0080),         # المعلا - عدن
    "YE2405": (12.7830, 44.9850),         # التواهي - عدن
    "YE2408": (12.8150, 45.0350),         # خور مكسر - عدن
    "YE2403": (12.8520, 44.9720),         # المنصورة - عدن
    "YE2404": (12.7800, 44.8700),         # البريقة - عدن
    "YE1926": (14.5425, 49.1242),         # المكلا - حضرموت
    "YE1911": (16.0530, 49.0000),         # تريم - حضرموت
    "YE1112": (13.9250, 44.1470),         # جبلة - إب
    "YE2006 / YE2007": (14.2600, 43.6500),# وصاب - ذمار
    "YE2006": (14.3300, 43.7500),         # وصاب العالي - ذمار
    "YE2007": (14.2100, 43.5800),         # وصاب السافل - ذمار
}

DISEASE_AR = {
    "AWD": "إسهال مائي (اشتباه كوليرا)",
    "awd": "إسهال مائي (اشتباه كوليرا)",
    "cholera": "إسهال مائي (اشتباه كوليرا)",
    "measles": "حصبة",
    "dengue": "حمى الضنك",
    "diphtheria": "دفتيريا",
    "malaria": "ملاريا",
    "bloody_diarrhea": "إسهال دموي (دوسنتاريا)",
    "fever_unspecified": "حمى غير محددة",
    "unknown": "حالة غير محددة",
    "none": "بلا حالة مرضية"
}

DISEASE_COLORS = {
    "إسهال مائي (اشتباه كوليرا)": "#DC2626",
    "حصبة": "#EA580C",
    "حمى الضنك": "#D97706",
    "دفتيريا": "#7C3AED",
    "ملاريا": "#0D9488",
    "إسهال دموي (دوسنتاريا)": "#BE185D",
    "حمى غير محددة": "#3B82F6",
    "حالة غير محددة": "#64748B"
}

STATUS_LABELS = {
    "new": "جديد — بانتظار المراجعة",
    "open": "جديد — بانتظار المراجعة",
    "pending": "جديد — بانتظار المراجعة",
    "confirmed": "✅ مؤكد",
    "verified": "🔍 تم التحقق ميدانياً",
    "false_alarm": "❌ إنذار كاذب",
}

# ==============================================================================
# 3. إعداد الاتصال بـ Supabase (يقرأ من Streamlit Secrets أو ملف .env تلقائياً)
# ==============================================================================
def get_secret(key, default=""):
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()

SUPABASE_URL  = get_secret("SUPABASE_URL")
SUPABASE_KEY  = get_secret("SUPABASE_ANON_KEY") or get_secret("SUPABASE_KEY")
TABLE_CASES   = get_secret("TABLE_CASES", "cases")
TABLE_REPORTS = get_secret("TABLE_REPORTS", "reports")
TABLE_ALERTS  = get_secret("TABLE_ALERTS", "alerts")

@st.cache_resource
def init_supabase(url, key):
    if SUPABASE_AVAILABLE and url and key:
        try:
            return create_client(url, key)
        except Exception:
            return None
    return None

sb_client = init_supabase(SUPABASE_URL, SUPABASE_KEY)

# ==============================================================================
# 4. تحميل ملفات المساندة (gazetteer_32.csv + yemen_adm2.geojson)
# ==============================================================================
@st.cache_data
def load_gazetteer():
    gaz_by_alias = {}
    gaz_by_code = {}
    for path in ["gazetteer_32.csv", os.path.join("data", "gazetteer_32.csv")]:
        if os.path.exists(path):
            try:
                df_gaz = pd.read_csv(path, encoding="cp1256", sep=";")
            except Exception:
                df_gaz = pd.read_csv(path, encoding="utf-8", sep=None, engine="python")
            for _, r in df_gaz.iterrows():
                alias = str(r.iloc[0]).strip()
                dist  = str(r.iloc[1]).strip()
                code  = str(r.iloc[2]).strip()
                gov   = str(r.iloc[3]).strip()
                info = {"district": dist, "code": code, "gov": gov}
                gaz_by_alias[alias] = info
                if code not in gaz_by_code:
                    gaz_by_code[code] = info
            break
    return gaz_by_alias, gaz_by_code

@st.cache_data
def load_geojson():
    for path in ["yemen_adm2.geojson", os.path.join("data", "yemen_adm2.geojson")]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            pcode_names = {}
            for feat in data.get("features", []):
                props = feat.get("properties", {})
                pcode = str(props.get("ADM2_PCODE") or "").strip()
                if pcode:
                    pcode_names[pcode] = {
                        "district": str(props.get("ADM2_AR") or props.get("ADM2_EN") or pcode).strip(),
                        "gov": str(props.get("ADM1_AR") or props.get("ADM1_EN") or "اليمن").strip()
                    }
            return data, path, pcode_names
    return None, None, {}

gaz_by_alias, gaz_by_code = load_gazetteer()
geojson_data, geojson_path, geojson_pcode_names = load_geojson()

def resolve_location_row(loc_text, dist_code=None, lat=None, lng=None):
    code = str(dist_code).strip() if pd.notna(dist_code) and str(dist_code).strip() not in ["", "None", "nan"] else ""
    dist, gov = "", ""

    if code and code in gaz_by_code:
        dist = gaz_by_code[code]["district"]
        gov  = gaz_by_code[code]["gov"]
    elif code and code in geojson_pcode_names:
        dist = geojson_pcode_names[code]["district"]
        gov  = geojson_pcode_names[code]["gov"]

    loc_str = str(loc_text).strip() if pd.notna(loc_text) else ""
    if (not code or not dist) and loc_str:
        if loc_str in gaz_by_alias:
            g = gaz_by_alias[loc_str]
            code = code or g["code"]
            dist = dist or g["district"]
            gov  = gov or g["gov"]
        else:
            for alias, g in gaz_by_alias.items():
                if alias and alias in loc_str:
                    code = code or g["code"]
                    dist = dist or g["district"]
                    gov  = gov or g["gov"]
                    break

    code = code or "NONE"
    dist = dist or (loc_str if loc_str else (code if code != "NONE" else "غير محدد"))
    gov  = gov or "اليمن"

    final_lat, final_lng = None, None
    try:
        if pd.notna(lat) and str(lat).strip() not in ["", "None", "nan"]:
            final_lat = float(lat)
        if pd.notna(lng) and str(lng).strip() not in ["", "None", "nan"]:
            final_lng = float(lng)
    except Exception:
        pass

    if (final_lat is None or final_lng is None) and code in FALLBACK_COORDS:
        final_lat, final_lng = FALLBACK_COORDS[code]

    return pd.Series([dist, code, gov, final_lat, final_lng])

# ==============================================================================
# 5. دوال جلب البيانات: (أ) مباشرة من Supabase  |  (ب) احتياطي من CSV المحلي
# ==============================================================================
def safe_select(table_name, limit=500):
    """قراءة آمنة ترتّب حسب created_at وتدعم UUID أو أرقام ID بدون أخطاء"""
    try:
        return sb_client.table(table_name).select("*").order("created_at", desc=True).limit(limit).execute().data or []
    except Exception:
        return sb_client.table(table_name).select("*").limit(limit).execute().data or []

def fetch_from_supabase():
    if not sb_client:
        return None, None, "لم يتم ضبط مفاتيح Supabase بعد."

    try:
        cases_rows = safe_select(TABLE_CASES, limit=500)
    except Exception as e:
        return None, None, f"تعذر قراءة جدول ({TABLE_CASES}): {e}"

    reports_map = {}
    try:
        rep_rows = safe_select(TABLE_REPORTS, limit=500)
        for r in rep_rows:
            if r.get("id") is not None:
                reports_map[str(r.get("id"))] = r
    except Exception:
        pass

    alerts_rows = []
    try:
        alerts_rows = safe_select(TABLE_ALERTS, limit=200)
    except Exception:
        pass

    if not cases_rows:
        return pd.DataFrame(), alerts_rows, None

    normalized = []
    for idx, c in enumerate(cases_rows):
        rep_id = c.get("report_id")
        rep = reports_map.get(str(rep_id), {}) if rep_id is not None else {}
        disease_raw = c.get("disease") or c.get("suspected_disease") or "unknown"
        created_raw = c.get("created_at") or rep.get("created_at") or datetime.now().isoformat()
        try:
            dt = pd.to_datetime(created_raw).date()
        except Exception:
            dt = datetime.now().date()

        raw_id = rep_id if rep_id is not None else (c.get("id") or (idx + 1))
        short_id = str(raw_id)[:8] if len(str(raw_id)) > 10 else str(raw_id)

        normalized.append({
            "msg_id": short_id,
            "transcript": c.get("transcript") or rep.get("transcript") or "لا يوجد نص مفرّغ",
            "raw_audio_url": c.get("raw_audio_url") or rep.get("raw_audio_url") or rep.get("audio_url") or "",
            "disease": str(disease_raw).strip(),
            "count": c.get("count"),
            "age_group": c.get("age_group") or "unknown",
            "deaths": c.get("deaths") if c.get("deaths") is not None else 0,
            "location_text": c.get("location_text") or "",
            "district_code_raw": c.get("district_code") or "",
            "lat_raw": c.get("lat"),
            "lng_raw": c.get("lng"),
            "is_duplicate": bool(c.get("is_duplicate", False)),
            "rumor": c.get("rumor") or rep.get("rumor"),
            "urgency": c.get("urgency") or "routine",
            "confidence": c.get("confidence") if c.get("confidence") is not None else 0.85,
            "report_date": dt
        })

    df_live = pd.DataFrame(normalized)
    df_live[["district", "district_code", "gov", "lat", "lng"]] = df_live.apply(
        lambda r: resolve_location_row(r["location_text"], r["district_code_raw"], r["lat_raw"], r["lng_raw"]),
        axis=1
    )
    df_live["disease_ar"] = df_live["disease"].map(DISEASE_AR).fillna(df_live["disease"])
    df_live["count_clean"] = pd.to_numeric(df_live["count"], errors="coerce").fillna(0).astype(int)
    df_live["deaths_clean"] = pd.to_numeric(df_live["deaths"], errors="coerce").fillna(0).astype(int)
    return df_live, alerts_rows, None

@st.cache_data
def load_csv_fallback():
    csv_path = "results.csv" if os.path.exists("results.csv") else os.path.join("data", "results.csv")
    df_res = pd.read_csv(csv_path, encoding="utf-8")
    df_res["raw_audio_url"] = ""
    df_res[["district", "district_code", "gov", "lat", "lng"]] = df_res.apply(
        lambda r: resolve_location_row(r["location_text"]),
        axis=1
    )
    df_res["disease_ar"] = df_res["disease"].map(DISEASE_AR).fillna(df_res["disease"])
    df_res["count_clean"] = pd.to_numeric(df_res["count"], errors="coerce").fillna(0).astype(int)
    df_res["deaths_clean"] = pd.to_numeric(df_res["deaths"], errors="coerce").fillna(0).astype(int)
    today = datetime.now().date()
    day_offsets = [4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
    df_res["report_date"] = [today - timedelta(days=day_offsets[i % len(day_offsets)]) for i in range(len(df_res))]
    return df_res

def update_alert_in_supabase(alert_id, new_status):
    """يدعم تحديث جدول alerts سواء كان id رقماً (int) أو UUID (نص)"""
    if not sb_client or alert_id is None:
        return False, "غير متصل بـ Supabase"
    try:
        sb_client.table(TABLE_ALERTS).update({"status": new_status}).eq("id", alert_id).execute()
        return True, None
    except Exception as e:
        return False, str(e)

def build_alerts_list(cases_data, db_alerts=None):
    if db_alerts:
        formatted = []
        for a in db_alerts:
            code = str(a.get("district_code") or "NONE").strip()
            g = gaz_by_code.get(code) or geojson_pcode_names.get(code) or {}
            dist = a.get("district") or g.get("district") or code
            gov  = a.get("gov") or g.get("gov") or "اليمن"
            dis_raw = str(a.get("disease") or "unknown").strip()
            dis_ar = DISEASE_AR.get(dis_raw, dis_raw)
            sev = str(a.get("severity") or "orange").lower()
            level = "red" if sev in ["red", "critical", "emergency", "high"] else "orange"
            label = "🔴 تنبيه أحمر (حرج)" if level == "red" else "🟠 تنبيه برتقالي (تحذير)"
            status_raw = str(a.get("status") or "new").lower()
            formatted.append({
                "id": a.get("id"),
                "from_db": True,
                "code": code,
                "district": dist,
                "gov": gov,
                "disease": dis_ar,
                "count": int(a.get("case_count") or a.get("count") or 0),
                "deaths": int(a.get("deaths") or 0),
                "level": level,
                "label": label,
                "reason": a.get("reason") or f"تنبيه آلي خلال نافذة {a.get('window_hours', 72)} ساعة",
                "status_raw": status_raw
            })
        formatted.sort(key=lambda x: (0 if x["level"] == "red" else 1, -x["count"]))
        return formatted

    alerts = []
    if cases_data.empty:
        return alerts
    for (code, dist, gov, dis, dis_ar), grp in cases_data.groupby(["district_code", "district", "gov", "disease", "disease_ar"]):
        if code == "NONE":
            continue
        c_sum = int(grp["count_clean"].sum())
        d_sum = int(grp["deaths_clean"].sum())
        dis_l = str(dis).lower()
        if dis_l in ["awd", "cholera"] and d_sum >= 1:
            alerts.append({"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (حرج)", "reason": f"وفاة مرتبطة بإسهال مائي + {c_sum} حالة", "status_raw": "new"})
        elif dis_l == "measles" and c_sum >= 1:
            alerts.append({"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (فوري)", "reason": f"{c_sum} حالة حصبة تستدعي استجابة فورية", "status_raw": "new"})
        elif dis_l == "diphtheria" and c_sum >= 1:
            alerts.append({"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (فوري)", "reason": "اشتباه دفتيريا (مرض خطير)", "status_raw": "new"})
        elif dis_l in ["awd", "cholera"] and c_sum >= 3:
            alerts.append({"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "deaths": d_sum, "level": "orange", "label": "🟠 تنبيه برتقالي (تفشّي)", "reason": f"{c_sum} حالات إسهال مائي خلال 72 ساعة", "status_raw": "new"})
        elif dis_l == "dengue" and c_sum >= 5:
            alerts.append({"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "deaths": d_sum, "level": "orange", "label": "🟠 تنبيه برتقالي (تحذير)", "reason": f"انتشار ضنك ({c_sum} حالات)", "status_raw": "new"})
    alerts.sort(key=lambda x: (0 if x["level"] == "red" else 1, -x["count"]))
    return alerts

if "alert_status" not in st.session_state:
    st.session_state.alert_status = {}

# ==============================================================================
# 6. القائمة الجانبية (اختيار المصدر + التحديث المباشر + الفلاتر)
# ==============================================================================
with st.sidebar:
    st.markdown("""
    <div style="background:#0F293A; color:white; padding:14px; border-radius:10px; text-align:center; margin-bottom:12px;">
        <div style="font-size:1.5rem; font-weight:800;">📡 رادار سند</div>
        <div style="font-size:0.8rem; color:#CBD5E1;">الإنذار المبكر بالأوبئة — بث مباشر</div>
    </div>
    """, unsafe_allow_html=True)

    default_mode_idx = 0 if sb_client else 1
    data_source = st.radio(
        "🔌 مصدر البيانات:",
        ["البوت المباشر (Supabase)", "بيانات تجريبية (CSV المحلي)"],
        index=default_mode_idx
    )

    use_live = (data_source == "البوت المباشر (Supabase)")
    auto_refresh = st.toggle("⚡ تحديث تلقائي كل 10 ثوانٍ (بث مباشر)", value=bool(sb_client and use_live))
    if st.button("🔄 تحديث البيانات الآن", use_container_width=True, type="primary"):
        st.rerun()

    st.divider()
    st.subheader("🎛️ إعدادات الخريطة")
    map_style = st.selectbox(
        "نمط الخريطة:",
        ["خريطة المدن بالعربي (Google)", "خريطة مفتوحة (OpenStreetMap)", "قمر صناعي هجين (Satellite)"]
    )
    show_labels = st.checkbox("إظهار أسماء المدن وعدد الحالات", value=True)
    show_rumors = st.checkbox("إظهار طبقة الشائعات الصحية", value=True)

    st.divider()
    st.subheader("⚙️ حالة الاتصال")
    if sb_client:
        st.success("Supabase: متصل ✅")
    else:
        st.warning("Supabase: بانتظار وضع المفاتيح في .env أو Secrets")
    if geojson_data:
        st.success("حدود المديريات (GeoJSON): مفعّلة ✅")
    else:
        st.info("حدود المديريات: نقاط تفاعلية")

# ==============================================================================
# 7. دالة العرض الرئيسية (تدعم التحديث اللحظي كل 10 ثوانٍ)
# ==============================================================================
def render_dashboard():
    live_error = None
    db_alerts = None
    is_live_active = False

    if use_live:
        df_fetched, db_alerts, live_error = fetch_from_supabase()
        if df_fetched is not None and not live_error:
            df = df_fetched
            is_live_active = True
        else:
            st.warning(f"⚠️ {live_error} — تم عرض البيانات المحلية مؤقتاً.")
            df = load_csv_fallback()
    else:
        df = load_csv_fallback()

    badge_html = (
        '<span class="badge-live">● متصل مباشرة ببوت رادار السحابي</span>'
        if is_live_active
        else '<span class="badge-demo">● وضع التجربة المحلي (CSV)</span>'
    )
    last_update_str = datetime.now().strftime("%H:%M:%S")

    st.markdown(f"""
    <div class="hero-banner">
        <div>
            <div class="hero-title">📡 رادار سند — لوحة قيادة الترصد الوبائي المجتمعي</div>
            <div class="hero-sub">تحويل رسائل المجتمع الصوتية باللهجة اليمنية إلى إنذار مبكر فوري يغذي النظام الوطني eIDEWS</div>
        </div>
        <div class="hero-badges">
            {badge_html}
            <span class="badge-acc">آخر تحديث: {last_update_str}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if df.empty:
        st.info("📡 الاتصال بقاعدة بيانات رادار سند (Supabase) شغّال بنجاح! أرسل الآن رسالة صوتية لبوت تيليجرام وستظهر الحالة على الخريطة خلال ثوانٍ تلقائياً.")
        return

    cases_df = df[df["disease"].astype(str).str.lower() != "none"].copy()

    f_col1, f_col2 = st.columns(2)
    all_govs = ["جميع المحافظات"] + sorted([g for g in cases_df["gov"].dropna().unique().tolist() if g not in ["غير محدد", ""]])
    all_diseases = ["جميع الأمراض"] + sorted(cases_df["disease_ar"].dropna().unique().tolist())
    selected_gov = f_col1.selectbox("تصفية حسب المحافظة:", all_govs, key="gov_filter")
    selected_disease = f_col2.selectbox("تصفية حسب المرض:", all_diseases, key="dis_filter")

    filtered_cases = cases_df.copy()
    if selected_gov != "جميع المحافظات":
        filtered_cases = filtered_cases[filtered_cases["gov"] == selected_gov]
    if selected_disease != "جميع الأمراض":
        filtered_cases = filtered_cases[filtered_cases["disease_ar"] == selected_disease]

    alerts = build_alerts_list(filtered_cases, db_alerts if (selected_gov == "جميع المحافظات" and selected_disease == "جميع الأمراض") else None)

    total_cases = int(filtered_cases["count_clean"].sum())
    total_deaths = int(filtered_cases["deaths_clean"].sum())
    affected_dists = filtered_cases[filtered_cases["district_code"] != "NONE"]["district_code"].nunique()
    red_alerts_cnt = sum(1 for a in alerts if a["level"] == "red")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">إجمالي الحالات المشتبهة</div>
            <div class="kpi-value">{total_cases}</div>
            <div class="kpi-sub">من أصل {len(filtered_cases)} سجل وبائي</div>
        </div>""", unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="kpi-card red">
            <div class="kpi-label">التنبيهات النشطة</div>
            <div class="kpi-value">{len(alerts)}</div>
            <div class="kpi-sub">منها {red_alerts_cnt} تنبيه أحمر حرج/فوري</div>
        </div>""", unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="kpi-card orange">
            <div class="kpi-label">الوفيات المبلّغ عنها</div>
            <div class="kpi-value">{total_deaths}</div>
            <div class="kpi-sub">تستدعي استجابة حمراء فورية</div>
        </div>""", unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="kpi-card teal">
            <div class="kpi-label">المديريات المتأثرة</div>
            <div class="kpi-value">{affected_dists}</div>
            <div class="kpi-sub">رصد فوري بأكواد OCHA</div>
        </div>""", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs([
        "🗺️ الخريطة الحية والتنبيهات",
        "📈 المنحنى الوبائي والشفافية",
        "📄 النشرة اليومية (SitRep)"
    ])

    # التبويب 1: الخريطة التفاعلية + التنبيهات
    with tab1:
        col_map, col_alerts = st.columns([2.15, 1])

        with col_map:
            st.subheader("🗺️ خريطة البؤر الوبائية في اليمن")
            if "Google" in map_style:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="https://mt1.google.com/vt/lyrs=m&hl=ar&x={x}&y={y}&z={z}", attr="Google Maps")
            elif "Satellite" in map_style:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="https://mt1.google.com/vt/lyrs=y&hl=ar&x={x}&y={y}&z={z}", attr="Google Satellite")
            else:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="OpenStreetMap")

            alert_color_by_code = {}
            for a in alerts:
                if a["code"] not in alert_color_by_code or a["level"] == "red":
                    alert_color_by_code[a["code"]] = "#DC2626" if a["level"] == "red" else "#F59E0B"

            valid_geo = filtered_cases.dropna(subset=["lat", "lng"])
            dist_summary = valid_geo.groupby(["district_code", "district", "gov"]).agg(
                total_cases=("count_clean", "sum"),
                total_deaths=("deaths_clean", "sum"),
                lat=("lat", "mean"),
                lng=("lng", "mean"),
                diseases=("disease_ar", lambda x: "، ".join(sorted(set(x))))
            ).reset_index()

            if geojson_data and geojson_data.get("features"):
                cases_by_pcode = dict(zip(dist_summary["district_code"], dist_summary["total_cases"]))
                def district_style(feature):
                    pcode = feature.get("properties", {}).get("ADM2_PCODE", "")
                    if pcode in alert_color_by_code:
                        c = alert_color_by_code[pcode]
                        return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.55}
                    elif pcode in cases_by_pcode:
                        return {"fillColor": "#3B82F6", "color": "#1E293B", "weight": 1, "fillOpacity": 0.4}
                    return {"fillColor": "#CBD5E1", "color": "#64748B", "weight": 0.6, "fillOpacity": 0.1}

                avail_props = geojson_data["features"][0].get("properties", {})
                tooltip_fields = [k for k in ["ADM2_AR", "ADM2_EN", "ADM1_AR", "ADM2_PCODE"] if k in avail_props]
                folium.GeoJson(
                    geojson_data,
                    name="حدود المديريات (OCHA)",
                    style_function=district_style,
                    tooltip=folium.GeoJsonTooltip(fields=tooltip_fields, localize=True) if tooltip_fields else None
                ).add_to(m)

            plotted_points = []
            for _, row in dist_summary.iterrows():
                lat, lng = float(row["lat"]), float(row["lng"])
                code = row["district_code"]
                plotted_points.append([lat, lng])
                color = alert_color_by_code.get(code, "#2563EB")
                radius = max(7, min(20, 6 + int(row["total_cases"]) * 0.85))
                short_name = str(row["district"]).split(" أو ")[0]

                popup_html = f"""
                <div style="direction:rtl; text-align:right; font-family:Tahoma, Arial; min-width:190px; line-height:1.6;">
                    <div style="background:{color}; color:white; padding:6px 10px; border-radius:6px; font-weight:bold; margin-bottom:6px;">
                        {row['district']} — {row['gov']}
                    </div>
                    <b>كود المديرية:</b> {code}<br>
                    <b>إجمالي الحالات:</b> {row['total_cases']} حالة<br>
                    <b>الوفيات:</b> {row['total_deaths']}<br>
                    <b>الأمراض المرصودة:</b> {row['diseases']}
                </div>
                """

                if color in ["#DC2626", "#F59E0B"]:
                    folium.CircleMarker(
                        location=[lat, lng], radius=radius + 7, color=color, weight=1,
                        fill=True, fill_color=color, fill_opacity=0.22
                    ).add_to(m)

                folium.CircleMarker(
                    location=[lat, lng], radius=radius, color="#FFFFFF", weight=2,
                    fill=True, fill_color=color, fill_opacity=0.9,
                    tooltip=f"{short_name} ({row['gov']}): {row['total_cases']} حالة",
                    popup=folium.Popup(popup_html, max_width=260)
                ).add_to(m)

                if show_labels:
                    folium.Marker(
                        location=[lat, lng],
                        icon=folium.DivIcon(
                            icon_size=(120, 24), icon_anchor=(-10, 12),
                            html=f"""
                            <div style="
                                background: rgba(15, 41, 58, 0.88); color: #FFFFFF;
                                padding: 2px 7px; border-radius: 6px; font-size: 11px;
                                font-weight: bold; font-family: Tahoma, Arial; white-space: nowrap;
                                border-right: 3px solid {color}; box-shadow: 0 1px 4px rgba(0,0,0,0.3);
                                width: fit-content;
                            ">{short_name} ({row['total_cases']})</div>
                            """
                        )
                    ).add_to(m)

            if len(plotted_points) >= 2:
                m.fit_bounds(plotted_points, padding=(35, 35))
            elif len(plotted_points) == 1:
                m.location = plotted_points[0]
                m.zoom_start = 10

            legend_html = """
            <div style="
                position: fixed; bottom: 18px; right: 18px; z-index: 9999;
                background: rgba(255, 255, 255, 0.95); padding: 10px 14px;
                border-radius: 10px; border: 1px solid #CBD5E1; box-shadow: 0 2px 10px rgba(0,0,0,0.15);
                direction: rtl; text-align: right; font-family: Tahoma, Arial; font-size: 12px;
            ">
                <div style="font-weight:bold; margin-bottom:5px; color:#0F293A;">مفتاح الخريطة</div>
                <div><span style="display:inline-block;width:11px;height:11px;background:#DC2626;border-radius:50%;margin-left:6px;"></span>تنبيه أحمر (حرج / حصبة / وفاة)</div>
                <div><span style="display:inline-block;width:11px;height:11px;background:#F59E0B;border-radius:50%;margin-left:6px;"></span>تنبيه برتقالي (تفشّي إسهال / ضنك)</div>
                <div><span style="display:inline-block;width:11px;height:11px;background:#2563EB;border-radius:50%;margin-left:6px;"></span>حالات متفرقة تحت المتابعة</div>
            </div>
            """
            m.get_root().html.add_child(folium.Element(legend_html))
            st_folium(m, use_container_width=True, height=520, returned_objects=[])

            if show_rumors and "rumor" in df.columns:
                rumors_df = df[df["rumor"].notna() & (df["rumor"].astype(str).str.strip() != "")]
                if not rumors_df.empty:
                    st.markdown(f"""
                    <div class="rumor-box">
                        <b>📢 رصد الشائعات الصحية (Infodemic Radar):</b><br>
                        «{rumors_df.iloc[0]['rumor']}»
                    </div>
                    """, unsafe_allow_html=True)

        with col_alerts:
            st.subheader(f"🚨 التنبيهات الفورية ({len(alerts)})")
            if not alerts:
                st.success("لا توجد تنبيهات نشطة حالياً.")
            for a in alerts:
                aid = str(a["id"])
                status_raw = a.get("status_raw", "new") if a.get("from_db") else st.session_state.alert_status.get(aid, "new")
                if aid in st.session_state.alert_status:
                    status_raw = st.session_state.alert_status[aid]
                status_ar = STATUS_LABELS.get(status_raw, status_raw)
                pill_cls = "confirmed" if status_raw == "confirmed" else ("verified" if status_raw == "verified" else ("false" if status_raw == "false_alarm" else ""))
                card_cls = "orange" if a["level"] == "orange" else ""

                st.markdown(f"""
                <div class="alert-card {card_cls}">
                    <div class="alert-title">{a['label']} — {a['district']} ({a['gov']})</div>
                    <div class="alert-meta">المرض: <b>{a['disease']}</b> | الحالات: <b>{a['count']}</b> | الوفيات: <b>{a['deaths']}</b></div>
                    <div class="alert-reason">{a['reason']}</div>
                    <span class="status-pill {pill_cls}">{status_ar}</span>
                </div>
                """, unsafe_allow_html=True)

                b1, b2, b3 = st.columns(3)
                if b1.button("تأكيد", key=f"conf_{aid}", use_container_width=True):
                    st.session_state.alert_status[aid] = "confirmed"
                    if a.get("from_db"):
                        ok, err = update_alert_in_supabase(a["id"], "confirmed")
                        if not ok:
                            st.error(f"تعذر الحفظ في القاعدة: {err}")
                    st.toast(f"تم تأكيد تنبيه {a['district']}")
                    st.rerun()
                if b2.button("تم التحقق", key=f"ver_{aid}", use_container_width=True):
                    st.session_state.alert_status[aid] = "verified"
                    if a.get("from_db"):
                        ok, err = update_alert_in_supabase(a["id"], "verified")
                        if not ok:
                            st.error(f"تعذر الحفظ في القاعدة: {err}")
                    st.toast(f"تم التحقق من تنبيه {a['district']}")
                    st.rerun()
                if b3.button("إنذار كاذب", key=f"fal_{aid}", use_container_width=True):
                    st.session_state.alert_status[aid] = "false_alarm"
                    if a.get("from_db"):
                        ok, err = update_alert_in_supabase(a["id"], "false_alarm")
                        if not ok:
                            st.error(f"تعذر الحفظ في القاعدة: {err}")
                    st.toast(f"تم تصنيف تنبيه {a['district']} كإنذار كاذب")
                    st.rerun()

    # التبويب 2: المنحنى الوبائي + الشفافية
    with tab2:
        c_chart1, c_chart2 = st.columns([1.4, 1])

        with c_chart1:
            st.subheader("📈 المنحنى الوبائي اليومي (Epi Curve)")
            epi = filtered_cases.groupby(["report_date", "disease_ar"])["count_clean"].sum().reset_index()
            if not epi.empty:
                fig1 = px.bar(
                    epi, x="report_date", y="count_clean", color="disease_ar",
                    color_discrete_map=DISEASE_COLORS, barmode="stack",
                    labels={"report_date": "التاريخ", "count_clean": "عدد الحالات", "disease_ar": "المرض"}
                )
                fig1.update_layout(
                    plot_bgcolor="white", paper_bgcolor="white",
                    font=dict(family="Cairo, Arial", size=12),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig1, use_container_width=True)

        with c_chart2:
            st.subheader("📍 المديريات الأكثر تسجيلاً للحالات")
            top_d = filtered_cases[filtered_cases["district_code"] != "NONE"].groupby(
                ["district", "gov"]
            )["count_clean"].sum().reset_index().sort_values("count_clean", ascending=True).tail(8)
            if not top_d.empty:
                top_d["label"] = top_d["district"].astype(str).str.split(" أو ").str[0] + " (" + top_d["gov"].astype(str) + ")"
                fig2 = px.bar(
                    top_d, x="count_clean", y="label", orientation="h", text="count_clean",
                    color="count_clean", color_continuous_scale=["#38BDF8", "#F59E0B", "#DC2626"],
                    labels={"count_clean": "عدد الحالات", "label": "المديرية"}
                )
                fig2.update_layout(
                    plot_bgcolor="white", paper_bgcolor="white",
                    showlegend=False, coloraxis_showscale=False,
                    font=dict(family="Cairo, Arial", size=12)
                )
                st.plotly_chart(fig2, use_container_width=True)

        st.divider()
        st.subheader("🔍 الشفافية الكاملة — فحص البلاغات الصوتية والنصوص المستخرجة")
        msg_options = [
            f"بلاغ #{r['msg_id']} | {r['disease_ar']} | {r['district']} ({r['gov']}) — {r['count_clean']} حالة"
            for _, r in df.iterrows()
        ]
        chosen_idx = st.selectbox("اختر بلاغاً لعرض تفاصيله الكاملة:", range(len(df)), format_func=lambda i: msg_options[i])
        rec = df.iloc[chosen_idx]

        c_left, c_right = st.columns([1.3, 1])
        with c_left:
            st.markdown("**🎙️ النص المفرّغ من الصوتية (Whisper):**")
            st.info(rec["transcript"])

            audio_url = str(rec.get("raw_audio_url") or "").strip()
            local_audio = os.path.join("voices", f"{str(rec['msg_id']).zfill(2)}.ogg")
            if audio_url.startswith("http"):
                st.audio(audio_url)
            elif os.path.exists(local_audio):
                st.audio(local_audio)
            else:
                st.caption("💡 يظهر مشغّل الصوتية تلقائياً عند توفر رابط raw_audio_url من البوت.")

            if pd.notna(rec.get("rumor")) and str(rec.get("rumor")).strip():
                st.warning(f"📢 شائعة مرصودة: {rec['rumor']}")
            if bool(rec.get("is_duplicate", False)):
                st.error("🔁 تم اكتشافه كبلاغ مكرر (Deduplication) ولم يُضف للعدد.")

        with c_right:
            st.markdown("**🧠 البيانات المستخرجة بواسطة الذكاء الاصطناعي:**")
            st.write(f"- **المرض المشتبه:** {rec['disease_ar']}")
            st.write(f"- **العدد:** {rec['count_clean'] if pd.notna(rec['count']) else 'ناقص (تفعيل الاستيضاح)'}")
            st.write(f"- **الموقع المذكور:** {rec['location_text'] if pd.notna(rec['location_text']) and str(rec['location_text']).strip() else 'ناقص'}")
            st.write(f"- **المديرية الرسمية:** {rec['district']} ({rec['gov']}) — كود: `{rec['district_code']}`")
            st.write(f"- **الوفيات:** {rec['deaths_clean']} | **الاستعجال:** `{rec['urgency']}`")
            conf = float(rec["confidence"]) if pd.notna(rec["confidence"]) else 0.0
            conf = max(0.0, min(1.0, conf))
            st.write(f"- **درجة ثقة النموذج:** **{int(conf * 100)}%**")
            st.progress(conf)

        with st.expander(f"📋 عرض جدول جميع البلاغات ({len(df)} سجلاً)"):
            st.dataframe(
                df[["msg_id", "report_date", "disease_ar", "count_clean", "deaths_clean", "district", "gov", "district_code", "urgency", "confidence"]],
                use_container_width=True,
                hide_index=True
            )

    # التبويب 3: النشرة الوبائية اليومية (SitRep)
    with tab3:
        st.subheader("📄 النشرة الوبائية اليومية التلقائية (WHO SitRep)")
        today_str = datetime.now().strftime("%Y-%m-%d")
        all_alerts = build_alerts_list(cases_df, db_alerts)

        st.markdown(f"""
        <div style="background:white; padding:20px; border-radius:12px; border-right:5px solid #1B4965; box-shadow:0 2px 8px rgba(0,0,0,0.06); margin-bottom:14px;">
            <h3 style="margin-top:0; color:#0F293A;">ملخص تقرير الوضع الوبائي — {today_str}</h3>
            <ul>
                <li><b>إجمالي البلاغات المعالجة:</b> {len(df)} بلاغاً.</li>
                <li><b>إجمالي الحالات المشتبهة:</b> {int(cases_df['count_clean'].sum())} حالة في {cases_df[cases_df['district_code']!='NONE']['district_code'].nunique()} مديرية.</li>
                <li><b>الوفيات المبلّغ عنها:</b> {int(cases_df['deaths_clean'].sum())} حالة وفاة.</li>
                <li><b>التنبيهات النشطة:</b> {len(all_alerts)} تنبيهات ({sum(1 for a in all_alerts if a['level']=='red')} أحمر، {sum(1 for a in all_alerts if a['level']=='orange')} برتقالي).</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        alerts_rows_html = "".join([
            f"<tr><td>{a['label']}</td><td>{a['district']} ({a['gov']})</td><td>{a['disease']}</td><td>{a['count']}</td><td>{a['reason']}</td></tr>"
            for a in all_alerts
        ]) or "<tr><td colspan='5'>لا توجد تنبيهات نشطة حالياً</td></tr>"

        sitrep_html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>النشرة الوبائية اليومية - رادار ({today_str})</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
  body {{ font-family: 'Cairo', Arial, sans-serif; margin: 35px; color: #1e293b; line-height: 1.7; }}
  .header {{ background: linear-gradient(135deg, #0F293A, #1B4965); color: white; padding: 22px; border-radius: 10px; }}
  .kpis {{ display: flex; gap: 15px; margin: 20px 0; }}
  .kpi {{ flex: 1; background: #f8fafc; padding: 15px; border-radius: 8px; text-align: center; border-top: 4px solid #1b4965; border: 1px solid #e2e8f0; }}
  .kpi h2 {{ margin: 0; color: #0F293A; font-size: 28px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 10px; text-align: right; }}
  th {{ background: #1B4965; color: white; }}
  .note {{ background: #FEF3C7; padding: 12px 16px; border-radius: 8px; border-right: 4px solid #D97706; margin-top: 20px; }}
  @media print {{ .no-print {{ display: none; }} }}
</style>
</head>
<body>
  <button class="no-print" onclick="window.print()" style="padding:10px 22px; background:#1B4965; color:white; border:none; border-radius:8px; cursor:pointer; font-family:Cairo; font-weight:bold; margin-bottom:15px;">🖨️ طباعة / حفظ كـ PDF</button>
  <div class="header">
    <h1 style="margin:0;">📡 النشرة الوبائية اليومية (SitRep) — نظام رادار سند</h1>
    <p style="margin:5px 0 0 0; opacity:0.9;">التاريخ: {today_str} | طبقة الترصد المجتمعي الداعمة لنظام eIDEWS — فريق سند</p>
  </div>
  <div class="kpis">
    <div class="kpi"><h2>{int(cases_df['count_clean'].sum())}</h2><p>إجمالي الحالات المشتبهة</p></div>
    <div class="kpi"><h2>{len(all_alerts)}</h2><p>التنبيهات النشطة</p></div>
    <div class="kpi"><h2>{int(cases_df['deaths_clean'].sum())}</h2><p>الوفيات المبلّغ عنها</p></div>
    <div class="kpi"><h2>{cases_df[cases_df['district_code']!='NONE']['district_code'].nunique()}</h2><p>المديريات المتأثرة</p></div>
  </div>
  <h2>أولاً: التنبيهات النشطة والمديريات الأكثر خطراً</h2>
  <table>
    <tr><th>مستوى الخطر</th><th>المديرية (المحافظة)</th><th>المرض</th><th>الحالات</th><th>السبب</th></tr>
    {alerts_rows_html}
  </table>
  <h2>ثانياً: التوصيات الميدانية الفورية</h2>
  <ul>
    <li>توجيه فرق الاستجابة السريعة للمديريات ذات التنبيه الأحمر للتحقق الميداني الفوري.</li>
    <li>توفير محاليل الإرواء واللقاحات حسب الأولوية الجغرافية الظاهرة في الجدول أعلاه.</li>
    <li>مراجعة البلاغات ذات الثقة المتوسطة والتنسيق مع مكاتب الصحة المحلية عبر نظام eIDEWS.</li>
  </ul>
  <div class="note"><b>تنبيه أخلاقي وخصوصية:</b> جميع البيانات الواردة تمثل حالات «اشتباه» تستدعي التحقق الميداني ولا تُعد تشخيصاً طبياً نهائياً، مع إخفاء كامل لهويات المرضى.</div>
</body>
</html>"""

        st.download_button(
            label="⬇️ تحميل النشرة الوبائية اليومية (جاهزة للطباعة كـ PDF)",
            data=sitrep_html.encode("utf-8"),
            file_name=f"radar_sitrep_{today_str}.html",
            mime="text/html",
            type="primary"
        )

if auto_refresh and hasattr(st, "fragment"):
    @st.fragment(run_every=10)
    def live_fragment():
        render_dashboard()
    live_fragment()
else:
    render_dashboard()
