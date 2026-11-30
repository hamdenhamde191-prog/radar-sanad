import os
import json
import glob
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
# 1. إعدادات الصفحة والهوية البصرية (تصميم هادئ، مرتب، ومتجاوب)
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
        background-color: #F4F7FA;
    }
    h1, h2, h3, h4, p, div, span, label, li {
        text-align: right;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2.5rem;
        max-width: 95%;
    }


    /* إصلاح الخط الأسود العمودي عند إغلاق القائمة الجانبية في الوضع العربي RTL */
    section[data-testid="stSidebar"] {
        border-left: 1px solid #E2E8F0 !important;
        border-right: none !important;
        box-shadow: none !important;
    }
    section[data-testid="stSidebar"][aria-expanded="false"] {
        display: none !important;
        width: 0px !important;
        min-width: 0px !important;
        max-width: 0px !important;
        margin: 0px !important;
        padding: 0px !important;
        transform: none !important;
        visibility: hidden !important;
        overflow: hidden !important;
        border: none !important;
        box-shadow: none !important;
    }
    section[data-testid="stSidebar"] [style*="col-resize"],
    section[data-testid="stSidebar"] [style*="ew-resize"],
    div[data-testid="stSidebarResizeHandle"] {
        display: none !important;
    }

    /* الترويسة الرئيسية */
    .hero-banner {
        background: linear-gradient(135deg, #0D2535 0%, #1B4965 65%, #2A6F97 100%);
        color: #FFFFFF;
        padding: 20px 26px;
        border-radius: 16px;
        margin-bottom: 14px;
        box-shadow: 0 8px 22px rgba(13, 37, 53, 0.14);
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 14px;
    }
    .hero-title {
        font-size: 1.6rem;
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
        align-items: center;
    }
    .badge-live {
        background: rgba(16, 185, 129, 0.22);
        border: 1px solid #34D399;
        color: #A7F3D0 !important;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .badge-demo {
        background: rgba(245, 158, 11, 0.22);
        border: 1px solid #FBBF24;
        color: #FDE68A !important;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .badge-meta {
        background: rgba(255, 255, 255, 0.12);
        border: 1px solid rgba(255, 255, 255, 0.25);
        color: #FFFFFF !important;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* بطاقات المؤشرات KPI */
    .kpi-card {
        background: #FFFFFF;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
        border: 1px solid #E2E8F0;
        border-right: 5px solid #1B4965;
        margin-bottom: 10px;
    }
    .kpi-card.red { border-right-color: #DC2626; }
    .kpi-card.orange { border-right-color: #EA580C; }
    .kpi-card.teal { border-right-color: #0D9488; }
    .kpi-label { font-size: 0.84rem; color: #64748B; font-weight: 700; margin-bottom: 6px; }
    .kpi-value { font-size: 1.95rem; font-weight: 800; color: #0F172A; line-height: 1.1; }
    .kpi-sub { font-size: 0.76rem; color: #94A3B8; margin-top: 6px; }

    /* بطاقات التنبيهات */
    .alert-card {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 13px 15px;
        margin-bottom: 8px;
        border: 1px solid #E2E8F0;
        border-right: 5px solid #DC2626;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    .alert-card.orange { border-right-color: #F59E0B; }
    .alert-card.archived {
        background: #F8FAFC;
        border-right-color: #64748B;
        opacity: 0.94;
    }
    .alert-title { font-weight: 800; font-size: 0.94rem; color: #0F172A; margin-bottom: 4px; }
    .alert-meta { font-size: 0.83rem; color: #334155; margin-bottom: 3px; }
    .alert-reason { font-size: 0.77rem; color: #64748B; }
    .status-pill {
        display: inline-block;
        padding: 2px 10px;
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

    /* تنسيق التبويبات الرئيسية */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #FFFFFF;
        padding: 6px 8px;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
        margin-bottom: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 700;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1B4965 !important;
        color: #FFFFFF !important;
    }

    /* البطاقات المعلوماتية */
    .section-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 12px;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
    }
    .rumor-box {
        background: #FFFBEB;
        border: 1px solid #FCD34D;
        border-right: 5px solid #D97706;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 10px;
        color: #78350F;
        font-size: 0.88rem;
    }
    .pending-loc-box {
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        border-right: 5px solid #2563EB;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 10px;
        color: #1E3A8A;
        font-size: 0.88rem;
    }
    .step-chip {
        background: #F1F5F9;
        border: 1px solid #CBD5E1;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 8px;
        font-size: 0.86rem;
        color: #0F172A;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. قواميس الإحداثيات الاحتياطية وأسماء الأمراض بالعربي
# ==============================================================================
FALLBACK_COORDS = {
    "YE1520": (13.6350, 44.0750),         # التعزية (الحوبان) - تعز
    "YE1517": (13.5750, 44.0000),         # المظفر - تعز
    "YE1519": (13.5850, 44.0450),         # صالة - تعز
    "YE1518": (13.5800, 44.0150),         # القاهرة - تعز
    "YE1514": (13.2140, 44.1260),         # الشمايتين - تعز
    "YE1505": (13.3160, 43.2500),         # المخاء - تعز
    "YE1310": (15.4200, 44.2600),         # بني الحارث - أمانة العاصمة
    "YE1305": (15.3000, 44.2050),         # السبعين - أمانة العاصمة
    "YE1307": (15.3540, 44.2060),         # التحرير - أمانة العاصمة
    "YE1308": (15.3700, 44.1750),         # معين - أمانة العاصمة
    "YE1309": (15.3900, 44.2100),         # الثورة - أمانة العاصمة
    "YE1302": (15.3650, 44.2300),         # شعوب - أمانة العاصمة
    "YE2919": (15.9880, 43.9430),         # خمر - عمران
    "YE1810": (15.0580, 43.2850),         # باجل - الحديدة
    "YE1819": (13.9330, 43.4830),         # حيس - الحديدة
    "YE1801": (15.7360, 43.0050),         # الزهرة - الحديدة
    "YE1823": (14.8020, 42.9540),         # الحالي - الحديدة
    "YE2402": (12.8850, 44.9800),         # الشيخ عثمان - عدن
    "YE2407": (12.7800, 45.0360),         # صيرة - عدن
    "YE2406": (12.7900, 45.0080),         # المعلا - عدن
    "YE2405": (12.7830, 44.9850),         # التواهي - عدن
    "YE2408": (12.8150, 45.0350),         # خور مكسر - عدن
    "YE2403": (12.8520, 44.9720),         # المنصورة - عدن
    "YE2404": (12.7800, 44.8700),         # البريقة - عدن
    "YE1926": (14.5425, 49.1242),         # المكلا - حضرموت
    "YE1911": (16.0530, 49.0000),         # تريم - حضرموت
    "YE1918": (15.9267, 48.6267),         # شبام - حضرموت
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
    "new": "جديد — بانتظار القرار",
    "open": "جديد — بانتظار القرار",
    "pending": "جديد — بانتظار القرار",
    "confirmed": "✅ مؤكد ميدانياً",
    "verified": "🔍 تم التحقق",
    "false_alarm": "❌ إنذار كاذب",
}

ARCHIVED_STATUSES = {"confirmed", "verified", "false_alarm"}
PENDING_LOC_CODES = {"NEEDS_CONFIRMATION", "UNKNOWN", "NONE", ""}

# ==============================================================================
# 3. إعداد الاتصال بـ Supabase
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
# 4. التحميل الذكي لملف المديريات (Gazetteer + أي ملف GeoJSON في المستودع)
# ==============================================================================
@st.cache_data
def load_gazetteer():
    gaz_by_alias = {}
    gaz_by_code = {}
    candidates = [
        "gazetteer_32.csv",
        os.path.join("data", "gazetteer_32.csv"),
    ] + glob.glob("*gazetteer*.csv") + glob.glob(os.path.join("*", "*gazetteer*.csv"))

    for path in candidates:
        if os.path.exists(path):
            try:
                df_gaz = pd.read_csv(path, encoding="cp1256", sep=";")
            except Exception:
                df_gaz = pd.read_csv(path, encoding="utf-8", sep=None, engine="python")
            if df_gaz.shape[1] >= 4:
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

def _extract_centroid(geometry):
    """حساب مركز المضلع تلقائياً لأي مديرية في ملف GeoJSON"""
    try:
        gtype = geometry.get("type", "")
        coords = geometry.get("coordinates", [])
        pts = []
        if gtype == "Polygon" and coords:
            pts = coords[0]
        elif gtype == "MultiPolygon" and coords:
            # نأخذ أكبر مضلع للمديرية
            largest = max(coords, key=lambda poly: len(poly[0]) if poly else 0)
            pts = largest[0]
        if pts:
            lngs = [p[0] for p in pts if len(p) >= 2]
            lats = [p[1] for p in pts if len(p) >= 2]
            if lats and lngs:
                return (sum(lats) / len(lats), sum(lngs) / len(lngs))
    except Exception:
        pass
    return None

def _find_prop_key(props, preferred_keys):
    lower_map = {k.lower(): k for k in props.keys()}
    for pk in preferred_keys:
        if pk.lower() in lower_map:
            return lower_map[pk.lower()]
    return None

@st.cache_data
def load_geojson():
    """يبحث تلقائياً عن أي ملف GeoJSON لمديريات اليمن بأي اسم داخل المشروع"""
    search_patterns = [
        "yemen_adm2.geojson",
        "*.geojson",
        os.path.join("data", "*.geojson"),
        os.path.join("*", "*.geojson"),
        "yemen*.json",
        os.path.join("data", "yemen*.json"),
        "*adm2*.json",
        os.path.join("*", "*adm2*.json"),
    ]
    seen = []
    for pat in search_patterns:
        for p in glob.glob(pat):
            if p not in seen and os.path.isfile(p):
                seen.append(p)

    # نعطي الأولوية للملف الذي يحتوي adm2 في اسمه
    seen.sort(key=lambda x: (0 if "adm2" in x.lower() else 1, len(x)))

    for path in seen:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) or "features" not in data or not data["features"]:
                continue

            sample_props = data["features"][0].get("properties", {})
            pcode_key = _find_prop_key(sample_props, ["ADM2_PCODE", "ADM2_CODE", "PCODE", "district_code", "pcode"])
            d_ar_key  = _find_prop_key(sample_props, ["ADM2_AR", "NAME_AR", "ADM2_NAME_AR", "district_ar", "ADM2_REF"])
            d_en_key  = _find_prop_key(sample_props, ["ADM2_EN", "NAME_EN", "ADM2_NAME", "NAME_2", "district"])
            g_ar_key  = _find_prop_key(sample_props, ["ADM1_AR", "GOV_AR", "ADM1_NAME_AR"])
            g_en_key  = _find_prop_key(sample_props, ["ADM1_EN", "GOV_EN", "ADM1_NAME", "NAME_1"])

            pcode_meta = {}
            for feat in data.get("features", []):
                props = feat.get("properties", {})
                pcode = str(props.get(pcode_key) or "").strip() if pcode_key else ""
                if pcode:
                    dist_name = str(props.get(d_ar_key) or props.get(d_en_key) or pcode).strip()
                    gov_name  = str(props.get(g_ar_key) or props.get(g_en_key) or "اليمن").strip()
                    centroid  = _extract_centroid(feat.get("geometry", {}))
                    pcode_meta[pcode] = {
                        "district": dist_name,
                        "gov": gov_name,
                        "centroid": centroid
                    }
            return data, path, pcode_meta, {
                "pcode": pcode_key, "d_ar": d_ar_key, "d_en": d_en_key, "g_ar": g_ar_key, "g_en": g_en_key
            }
        except Exception:
            continue
    return None, None, {}, {}

gaz_by_alias, gaz_by_code = load_gazetteer()
geojson_data, geojson_path, geojson_pcode_meta, geojson_keys = load_geojson()

def get_district_info_by_code(code):
    code = str(code or "").strip()
    if code in gaz_by_code:
        return gaz_by_code[code]["district"], gaz_by_code[code]["gov"]
    if code in geojson_pcode_meta:
        return geojson_pcode_meta[code]["district"], geojson_pcode_meta[code]["gov"]
    return "", ""

def resolve_location_row(loc_text, dist_code=None, lat=None, lng=None):
    code = str(dist_code).strip() if pd.notna(dist_code) and str(dist_code).strip() not in ["", "None", "nan"] else ""
    dist, gov = get_district_info_by_code(code)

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
    dist = dist or (loc_str if loc_str else ("بانتظار تأكيد الموقع" if code in PENDING_LOC_CODES else code))
    gov  = gov or "اليمن"

    final_lat, final_lng = None, None
    try:
        if pd.notna(lat) and str(lat).strip() not in ["", "None", "nan"]:
            final_lat = float(lat)
        if pd.notna(lng) and str(lng).strip() not in ["", "None", "nan"]:
            final_lng = float(lng)
    except Exception:
        pass

    if (final_lat is None or final_lng is None) and code in geojson_pcode_meta and geojson_pcode_meta[code].get("centroid"):
        final_lat, final_lng = geojson_pcode_meta[code]["centroid"]
    elif (final_lat is None or final_lng is None) and code in FALLBACK_COORDS:
        final_lat, final_lng = FALLBACK_COORDS[code]

    return pd.Series([dist, code, gov, final_lat, final_lng])

# ==============================================================================
# 5. دوال جلب وتحديث البيانات (Supabase الحي + CSV الاحتياطي)
# ==============================================================================
def safe_select(table_name, limit=500):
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
        for r in safe_select(TABLE_REPORTS, limit=500):
            if r.get("id") is not None:
                reports_map[str(r.get("id"))] = r
    except Exception:
        pass

    alerts_rows = []
    try:
        alerts_rows = safe_select(TABLE_ALERTS, limit=250)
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
    if not sb_client or alert_id is None:
        return False, "غير متصل بـ Supabase"
    try:
        sb_client.table(TABLE_ALERTS).update({"status": new_status}).eq("id", alert_id).execute()
        return True, None
    except Exception as e:
        return False, str(e)

def build_alerts_split(cases_data, db_alerts=None):
    """يقسّم التنبيهات تلقائياً إلى: (1) تنبيهات صحيحة (2) بلاغات بانتظار تأكيد الموقع"""
    valid_alerts = []
    pending_loc_alerts = []

    if db_alerts:
        for a in db_alerts:
            code = str(a.get("district_code") or "NONE").strip()
            dist_from_code, gov_from_code = get_district_info_by_code(code)
            dist = a.get("district") or dist_from_code or code
            gov  = a.get("gov") or gov_from_code or "اليمن"
            dis_raw = str(a.get("disease") or "unknown").strip()
            dis_ar = DISEASE_AR.get(dis_raw, dis_raw)
            sev = str(a.get("severity") or "orange").lower()
            level = "red" if sev in ["red", "critical", "emergency", "high"] else "orange"
            label = "🔴 تنبيه أحمر (حرج)" if level == "red" else "🟠 تنبيه برتقالي (تحذير)"
            status_raw = str(a.get("status") or "new").lower()
            cnt = int(a.get("case_count") or a.get("count") or 0)
            dth = int(a.get("deaths") or 0)

            count_display = f"{cnt} حالة" if cnt > 0 else "قيد الاستيضاح / حالة حرجة"
            item = {
                "id": a.get("id"),
                "from_db": True,
                "code": code,
                "district": dist,
                "gov": gov,
                "disease": dis_ar,
                "count": cnt,
                "count_display": count_display,
                "deaths": dth,
                "level": level,
                "label": label,
                "reason": a.get("reason") or f"رصد آلي خلال نافذة {a.get('window_hours', 72)} ساعة",
                "status_raw": status_raw
            }
            if code.upper() in PENDING_LOC_CODES or "NEEDS_CONFIRMATION" in code.upper():
                pending_loc_alerts.append(item)
            else:
                valid_alerts.append(item)
    elif not cases_data.empty:
        for (code, dist, gov, dis, dis_ar), grp in cases_data.groupby(["district_code", "district", "gov", "disease", "disease_ar"]):
            c_sum = int(grp["count_clean"].sum())
            d_sum = int(grp["deaths_clean"].sum())
            if str(code).upper() in PENDING_LOC_CODES:
                continue
            dis_l = str(dis).lower()
            item = None
            if dis_l in ["awd", "cholera"] and d_sum >= 1:
                item = {"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "count_display": f"{c_sum} حالة", "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (حرج)", "reason": f"وفاة مرتبطة بإسهال مائي + {c_sum} حالة", "status_raw": "new"}
            elif dis_l == "measles" and c_sum >= 1:
                item = {"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "count_display": f"{c_sum} حالة", "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (فوري)", "reason": f"{c_sum} حالة حصبة تستدعي استجابة فورية", "status_raw": "new"}
            elif dis_l == "diphtheria" and c_sum >= 1:
                item = {"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "count_display": f"{c_sum} حالة", "deaths": d_sum, "level": "red", "label": "🔴 تنبيه أحمر (فوري)", "reason": "اشتباه دفتيريا (مرض خطير)", "status_raw": "new"}
            elif dis_l in ["awd", "cholera"] and c_sum >= 3:
                item = {"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "count_display": f"{c_sum} حالة", "deaths": d_sum, "level": "orange", "label": "🟠 تنبيه برتقالي (تفشّي)", "reason": f"{c_sum} حالات إسهال مائي خلال 72 ساعة", "status_raw": "new"}
            elif dis_l == "dengue" and c_sum >= 5:
                item = {"id": f"{code}_{dis}", "from_db": False, "code": code, "district": dist, "gov": gov, "disease": dis_ar, "count": c_sum, "count_display": f"{c_sum} حالة", "deaths": d_sum, "level": "orange", "label": "🟠 تنبيه برتقالي (تحذير)", "reason": f"انتشار ضنك ({c_sum} حالات)", "status_raw": "new"}
            if item:
                valid_alerts.append(item)

    valid_alerts.sort(key=lambda x: (0 if x["level"] == "red" else 1, -x["count"]))
    return valid_alerts, pending_loc_alerts

if "alert_status" not in st.session_state:
    st.session_state.alert_status = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ==============================================================================
# 6. القائمة الجانبية (منظمة ونظيفة: المصدر + الفلاتر + إعدادات الخريطة)
# ==============================================================================
with st.sidebar:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#0D2535,#1B4965); color:white; padding:16px; border-radius:12px; text-align:center; margin-bottom:14px;">
        <div style="font-size:1.45rem; font-weight:800;">📡 رادار سند</div>
        <div style="font-size:0.78rem; color:#CBD5E1;">الإنذار المبكر بالأوبئة — فريق سند</div>
    </div>
    """, unsafe_allow_html=True)

    default_mode_idx = 0 if sb_client else 1
    data_source = st.radio(
        "🔌 مصدر البيانات:",
        ["البوت المباشر (Supabase)", "بيانات تجريبية (CSV المحلي)"],
        index=default_mode_idx
    )
    use_live = (data_source == "البوت المباشر (Supabase)")
    auto_refresh = st.toggle("⚡ تحديث تلقائي كل 10 ثوانٍ", value=False)
    if st.button("🔄 تحديث البيانات الآن", use_container_width=True, type="primary"):
        st.rerun()

    st.divider()
    st.subheader("🗺️ إعدادات الخريطة")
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
        st.warning("Supabase: بانتظار المفاتيح")
    if geojson_data:
        st.success(f"حدود المديريات: مفعّلة ✅ ({os.path.basename(geojson_path)})")
    else:
        st.info("حدود المديريات: نقاط تفاعلية (ضع ملف .geojson في المستودع)")

# ==============================================================================
# 7. دالة العرض الرئيسية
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

    # 1) الترويسة العلوية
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
            <div class="hero-sub">تحويل الرسائل الصوتية باللهجة اليمنية إلى إنذار مبكر فوري يغذي النظام الوطني eIDEWS</div>
        </div>
        <div class="hero-badges">
            {badge_html}
            <span class="badge-meta">آخر تحديث: {last_update_str}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2) شريط دليل تجربة المقيّم (مطوي افتراضياً حتى لا يزحم الشاشة)
    with st.expander("🧪 دليل تجربة المقيّم السريع (60 ثانية) — اضغط هنا لخطوات اختبار البوت والموقع", expanded=False):
        g1, g2, g3 = st.columns(3)
        with g1:
            st.markdown("""
            <div class="step-chip">
                <b>1) افتح بوت تيليجرام</b><br>
                اضغط <a href="https://t.me/radar_sanad_bot" target="_blank"><b>@radar_sanad_bot</b></a> وأرسل رسالة صوتية بلهجتك الطبيعية.
            </div>
            """, unsafe_allow_html=True)
        with g2:
            st.markdown("""
            <div class="step-chip">
                <b>2) جرّب أحد السيناريوهات</b><br>
                • «في الحوبان 4 أطفال يسهلون من أمس»<br>
                • «فيه ناس عندهم حمى» (بدون عدد/مكان للاختبار)
            </div>
            """, unsafe_allow_html=True)
        with g3:
            st.markdown("""
            <div class="step-chip">
                <b>3) شاهد النتيجة لحظياً هنا</b><br>
                اضغط زر <b>«🔄 تحديث البيانات الآن»</b> لترى البلاغ على الخريطة، وجرّب تأكيد تنبيه لنقله إلى الأرشيف.
            </div>
            """, unsafe_allow_html=True)

    if df.empty:
        st.info("📡 الاتصال بقاعدة بيانات رادار سند شغّال بنجاح! أرسل الآن أول رسالة صوتية لبوت تيليجرام لتظهر فوراً هنا.")
        return

    cases_df = df[df["disease"].astype(str).str.lower() != "none"].copy()

    # نقل فلاتر المحافظة والمرض إلى القائمة الجانبية ليبقى الوجه الرئيسي مرتباً وغير مزدحم
    with st.sidebar:
        st.divider()
        st.subheader("🎯 تصفية البيانات")
        all_govs = ["جميع المحافظات"] + sorted([g for g in cases_df["gov"].dropna().unique().tolist() if g not in ["غير محدد", ""]])
        all_diseases = ["جميع الأمراض"] + sorted(cases_df["disease_ar"].dropna().unique().tolist())
        selected_gov = st.selectbox("المحافظة:", all_govs, key="gov_filter")
        selected_disease = st.selectbox("المرض:", all_diseases, key="dis_filter")

    filtered_cases = cases_df.copy()
    if selected_gov != "جميع المحافظات":
        filtered_cases = filtered_cases[filtered_cases["gov"] == selected_gov]
    if selected_disease != "جميع الأمراض":
        filtered_cases = filtered_cases[filtered_cases["disease_ar"] == selected_disease]

    all_valid_alerts, pending_loc_alerts = build_alerts_split(
        filtered_cases,
        db_alerts if (selected_gov == "جميع المحافظات" and selected_disease == "جميع الأمراض") else None
    )

    # فصل التنبيهات فعلياً إلى «نشطة» و«أرشيف المعالجة»
    active_alerts = []
    archived_alerts = []
    for a in all_valid_alerts:
        aid = str(a["id"])
        effective_status = st.session_state.alert_status.get(aid, a.get("status_raw", "new"))
        a["effective_status"] = effective_status
        if effective_status in ARCHIVED_STATUSES:
            archived_alerts.append(a)
        else:
            active_alerts.append(a)

    # 3) بطاقات المؤشرات الأربعة (KPIs)
    total_cases = int(filtered_cases["count_clean"].sum())
    total_deaths = int(filtered_cases["deaths_clean"].sum())
    affected_dists = filtered_cases[~filtered_cases["district_code"].astype(str).str.upper().isin(PENDING_LOC_CODES)]["district_code"].nunique()
    red_active_cnt = sum(1 for a in active_alerts if a["level"] == "red")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">إجمالي الحالات المشتبهة</div>
            <div class="kpi-value">{total_cases}</div>
            <div class="kpi-sub">من أصل {len(filtered_cases)} بلاغ وبائي</div>
        </div>""", unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="kpi-card red">
            <div class="kpi-label">التنبيهات النشطة (بانتظار القرار)</div>
            <div class="kpi-value">{len(active_alerts)}</div>
            <div class="kpi-sub">{red_active_cnt} حرج/أحمر • {len(archived_alerts)} في الأرشيف</div>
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
            <div class="kpi-sub">مربوطة بأكواد OCHA الرسمية</div>
        </div>""", unsafe_allow_html=True)

    # 4) التبويبات الرئيسية الأربعة
    tab1, tab2, tab3, tab4 = st.tabs([
        "🗺️ الخريطة والتنبيهات",
        "📈 المنحنى والشفافية",
        "💬 اسأل رادار",
        "📄 النشرة اليومية (SitRep)"
    ])

    # ==========================================================================
    # التبويب 1: الخريطة الحية + عمود التنبيهات (نشطة / الأرشيف)
    # ==========================================================================
    with tab1:
        col_map, col_alerts = st.columns([1.95, 1.05], gap="medium")

        with col_map:
            st.subheader("🗺️ خريطة البؤر الوبائية في اليمن")
            if "Google" in map_style:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="https://mt1.google.com/vt/lyrs=m&hl=ar&x={x}&y={y}&z={z}", attr="Google Maps")
            elif "Satellite" in map_style:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="https://mt1.google.com/vt/lyrs=y&hl=ar&x={x}&y={y}&z={z}", attr="Google Satellite")
            else:
                m = folium.Map(location=[14.9, 45.8], zoom_start=7, tiles="OpenStreetMap")

            alert_color_by_code = {}
            for a in active_alerts:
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

            if geojson_data and geojson_data.get("features") and geojson_keys.get("pcode"):
                pcode_k = geojson_keys["pcode"]
                cases_by_pcode = dict(zip(dist_summary["district_code"], dist_summary["total_cases"]))
                def district_style(feature):
                    pcode = str(feature.get("properties", {}).get(pcode_k) or "").strip()
                    if pcode in alert_color_by_code:
                        c = alert_color_by_code[pcode]
                        return {"fillColor": c, "color": "#1E293B", "weight": 1.2, "fillOpacity": 0.55}
                    elif pcode in cases_by_pcode:
                        return {"fillColor": "#3B82F6", "color": "#1E293B", "weight": 1, "fillOpacity": 0.35}
                    return {"fillColor": "#CBD5E1", "color": "#94A3B8", "weight": 0.5, "fillOpacity": 0.08}

                tooltip_fields = [k for k in [geojson_keys.get("d_ar"), geojson_keys.get("d_en"), geojson_keys.get("g_ar"), pcode_k] if k]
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
                radius = max(7, min(20, 6 + int(row["total_cases"]) * 0.8))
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
                                background: rgba(13, 37, 53, 0.88); color: #FFFFFF;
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
                position: fixed; bottom: 16px; right: 16px; z-index: 9999;
                background: rgba(255, 255, 255, 0.95); padding: 9px 13px;
                border-radius: 10px; border: 1px solid #CBD5E1; box-shadow: 0 2px 10px rgba(0,0,0,0.12);
                direction: rtl; text-align: right; font-family: Tahoma, Arial; font-size: 11.5px;
            ">
                <div style="font-weight:bold; margin-bottom:4px; color:#0D2535;">مفتاح الخريطة</div>
                <div><span style="display:inline-block;width:10px;height:10px;background:#DC2626;border-radius:50%;margin-left:6px;"></span>تنبيه أحمر نشط (حرج / حصبة / وفاة)</div>
                <div><span style="display:inline-block;width:10px;height:10px;background:#F59E0B;border-radius:50%;margin-left:6px;"></span>تنبيه برتقالي نشط (تفشّي / ضنك)</div>
                <div><span style="display:inline-block;width:10px;height:10px;background:#2563EB;border-radius:50%;margin-left:6px;"></span>حالات تحت المتابعة / تمت معالجتها</div>
            </div>
            """
            m.get_root().html.add_child(folium.Element(legend_html))
            st_folium(m, use_container_width=True, height=510, returned_objects=[])

            # صندوق البلاغات بانتظار تأكيد الموقع (بدل تسرّب NEEDS_CONFIRMATION كتنبيه أحمر)
            if pending_loc_alerts:
                st.markdown(f"""
                <div class="pending-loc-box">
                    <b>⏳ بلاغات بانتظار تأكيد الموقع من المبلّغ ({len(pending_loc_alerts)}):</b><br>
                    فعّل الذكاء الاصطناعي حماية الموقع لعدد {len(pending_loc_alerts)} بلاغ لم يُذكر موقعها بدقة، وبانتظار رد المبلّغ عبر حلقة الاستيضاح قبل إضافتها للخريطة.
                </div>
                """, unsafe_allow_html=True)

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
            st.subheader("🚨 إدارة التنبيهات")
            sub_active, sub_arch = st.tabs([
                f"نشطة ({len(active_alerts)})",
                f"الأرشيف ({len(archived_alerts)})"
            ])

            with sub_active:
                if not active_alerts:
                    st.success("✅ جميع التنبيهات تمت مراجعتها ونقلها إلى الأرشيف!")
                else:
                    for a in active_alerts:
                        aid = str(a["id"])
                        card_cls = "orange" if a["level"] == "orange" else ""
                        st.markdown(f"""
                        <div class="alert-card {card_cls}">
                            <div class="alert-title">{a['label']} — {a['district']} ({a['gov']})</div>
                            <div class="alert-meta">المرض: <b>{a['disease']}</b> | <b>{a['count_display']}</b> | وفيات: <b>{a['deaths']}</b></div>
                            <div class="alert-reason">{a['reason']}</div>
                        </div>
                        """, unsafe_allow_html=True)

                        b1, b2, b3 = st.columns(3)
                        if b1.button("تأكيد", key=f"conf_{aid}", use_container_width=True):
                            st.session_state.alert_status[aid] = "confirmed"
                            if a.get("from_db"):
                                ok, err = update_alert_in_supabase(a["id"], "confirmed")
                                if not ok:
                                    st.error(f"تعذر الحفظ: {err}")
                            st.toast(f"✅ تم تأكيد تنبيه {a['district']} ونقله للأرشيف")
                            st.rerun()
                        if b2.button("تم التحقق", key=f"ver_{aid}", use_container_width=True):
                            st.session_state.alert_status[aid] = "verified"
                            if a.get("from_db"):
                                ok, err = update_alert_in_supabase(a["id"], "verified")
                                if not ok:
                                    st.error(f"تعذر الحفظ: {err}")
                            st.toast(f"🔍 تم التحقق من {a['district']} ونقله للأرشيف")
                            st.rerun()
                        if b3.button("إنذار كاذب", key=f"fal_{aid}", use_container_width=True):
                            st.session_state.alert_status[aid] = "false_alarm"
                            if a.get("from_db"):
                                ok, err = update_alert_in_supabase(a["id"], "false_alarm")
                                if not ok:
                                    st.error(f"تعذر الحفظ: {err}")
                            st.toast(f"❌ تم تصنيف تنبيه {a['district']} كإنذار كاذب ونقله للأرشيف")
                            st.rerun()

            with sub_arch:
                if not archived_alerts:
                    st.info("الأرشيف فارغ حالياً — أي تنبيه تضغط عليه «تأكيد» أو «تم التحقق» أو «إنذار كاذب» سيُحفظ هنا.")
                else:
                    for a in archived_alerts:
                        aid = str(a["id"])
                        st_raw = a["effective_status"]
                        st_ar = STATUS_LABELS.get(st_raw, st_raw)
                        pill_cls = "confirmed" if st_raw == "confirmed" else ("verified" if st_raw == "verified" else "false")
                        st.markdown(f"""
                        <div class="alert-card archived">
                            <div class="alert-title">{a['district']} ({a['gov']}) — {a['disease']}</div>
                            <div class="alert-meta">{a['count_display']} | وفيات: {a['deaths']}</div>
                            <span class="status-pill {pill_cls}">{st_ar}</span>
                        </div>
                        """, unsafe_allow_html=True)
                        if st.button("↩️ إعادة إلى التنبيهات النشطة", key=f"reopen_{aid}", use_container_width=True):
                            st.session_state.alert_status[aid] = "new"
                            if a.get("from_db"):
                                update_alert_in_supabase(a["id"], "new")
                            st.toast(f"تمت إعادة تنبيه {a['district']} إلى القائمة النشطة")
                            st.rerun()

    # ==========================================================================
    # التبويب 2: المنحنى الوبائي + الشفافية الكاملة للبلاغات
    # ==========================================================================
    with tab2:
        c_chart1, c_chart2 = st.columns([1.25, 1], gap="medium")

        with c_chart1:
            st.subheader("📈 المنحنى الوبائي اليومي (Epi Curve)")
            epi = filtered_cases.groupby(["report_date", "disease_ar"])["count_clean"].sum().reset_index()
            if not epi.empty:
                fig1 = px.bar(
                    epi, x="report_date", y="count_clean", color="disease_ar",
                    color_discrete_map=DISEASE_COLORS, barmode="stack",
                    labels={"report_date": "التاريخ", "count_clean": "عدد الحالات", "disease_ar": ""}
                )
                fig1.update_layout(
                    plot_bgcolor="white", paper_bgcolor="white",
                    font=dict(family="Cairo, Arial", size=12),
                    margin=dict(t=20, b=90, l=20, r=20),
                    legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5)
                )
                st.plotly_chart(fig1, use_container_width=True, config={"displayModeBar": False})

        with c_chart2:
            st.subheader("📍 المديريات الأكثر تسجيلاً للحالات")
            top_d = filtered_cases[~filtered_cases["district_code"].astype(str).str.upper().isin(PENDING_LOC_CODES)].groupby(
                ["district", "gov"]
            )["count_clean"].sum().reset_index().sort_values("count_clean", ascending=True).tail(8)
            if not top_d.empty:
                top_d["label"] = top_d["district"].astype(str).str.split(" أو ").str[0] + " (" + top_d["gov"].astype(str) + ")"
                fig2 = px.bar(
                    top_d, x="count_clean", y="label", orientation="h", text="count_clean",
                    color="count_clean", color_continuous_scale=["#38BDF8", "#F59E0B", "#DC2626"],
                    labels={"count_clean": "عدد الحالات", "label": ""}
                )
                fig2.update_layout(
                    plot_bgcolor="white", paper_bgcolor="white",
                    showlegend=False, coloraxis_showscale=False,
                    margin=dict(t=20, b=40, l=15, r=15),
                    font=dict(family="Cairo, Arial", size=12)
                )
                st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

        st.divider()
        st.subheader("🔍 الشفافية الكاملة — مسار الذكاء الاصطناعي لكل بلاغ")
        msg_options = [
            f"بلاغ #{r['msg_id']} | {r['disease_ar']} | {r['district']} ({r['gov']}) — {r['count_clean']} حالة"
            for _, r in df.iterrows()
        ]
        chosen_idx = st.selectbox("اختر بلاغاً لاستعراض نصه وبياناته المستخرجة:", range(len(df)), format_func=lambda i: msg_options[i])
        rec = df.iloc[chosen_idx]

        c_left, c_right = st.columns([1.25, 1], gap="medium")
        with c_left:
            st.markdown("**1️⃣ النص المفرّغ من الرسالة الصوتية (Whisper):**")
            st.info(rec["transcript"])

            audio_url = str(rec.get("raw_audio_url") or "").strip()
            local_audio = os.path.join("voices", f"{str(rec['msg_id']).zfill(2)}.ogg")
            if audio_url.startswith("http"):
                st.audio(audio_url)
            elif os.path.exists(local_audio):
                st.audio(local_audio)
            else:
                st.caption("🎙️ يظهر مشغّل الصوتية تلقائياً عند إرسال البوت لرابط الصوتية المباشر (`raw_audio_url`).")

            if pd.notna(rec.get("rumor")) and str(rec.get("rumor")).strip():
                st.warning(f"📢 شائعة صحية مرصودة: {rec['rumor']}")
            if bool(rec.get("is_duplicate", False)):
                st.error("🔁 تم اكتشافه كبلاغ مكرر (Deduplication) ولم يُضف للعدد.")

        with c_right:
            st.markdown("**2️⃣ الاستخراج الذكي وفق تعريفات WHO:**")
            st.write(f"- **المرض المشتبه:** {rec['disease_ar']}")
            st.write(f"- **العدد:** {rec['count_clean'] if pd.notna(rec['count']) else 'ناقص (تفعيل الاستيضاح)'}")
            st.write(f"- **الموقع المذكور:** {rec['location_text'] if pd.notna(rec['location_text']) and str(rec['location_text']).strip() else 'ناقص'}")
            st.write(f"- **المديرية الرسمية:** {rec['district']} ({rec['gov']}) — كود: `{rec['district_code']}`")
            st.write(f"- **الوفيات:** {rec['deaths_clean']} | **الاستعجال:** `{rec['urgency']}`")
            conf = float(rec["confidence"]) if pd.notna(rec["confidence"]) else 0.0
            conf = max(0.0, min(1.0, conf))
            st.write(f"- **درجة ثقة الذكاء الاصطناعي:** **{int(conf * 100)}%**")
            st.progress(conf)

        with st.expander(f"📋 عرض جدول جميع البلاغات ({len(df)} سجلاً)"):
            st.dataframe(
                df[["msg_id", "report_date", "disease_ar", "count_clean", "deaths_clean", "district", "gov", "district_code", "urgency", "confidence"]],
                use_container_width=True,
                hide_index=True
            )

    # ==========================================================================
    # التبويب 3: اسأل رادار (محادثة ذكية مباشرة على البيانات الحية — بلا أعطال)
    # ==========================================================================
    with tab3:
        st.subheader("💬 اسأل رادار — استعلام فوري مباشر عن الوضع الوبائي")
        st.caption("اضغط أي سؤال جاهز أو اكتب سؤالك عن أي محافظة أو مرض أو تنبيه، ليحلّل رادار البيانات الحية فوراً:")

        preset_questions = [
            "ما أخطر 5 مديريات حالياً؟",
            "ما توزيع الأمراض المسجلة؟",
            "كم عدد حالات الإسهال المائي؟",
            "كم عدد حالات الحصبة والوفيات؟",
            "ملخص التنبيهات النشطة والأرشيف"
        ]
        q_cols = st.columns(len(preset_questions))
        clicked_q = None
        for idx, pq in enumerate(preset_questions):
            if q_cols[idx].button(pq, key=f"pq_{idx}", use_container_width=True):
                clicked_q = pq

        user_q = st.chat_input("اسأل رادار (مثلاً: وضع تعز؟ أو كم حالة ضنك؟ أو أخطر المديريات؟)...")
        question = clicked_q or user_q

        def answer_live_query(q):
            q_clean = q.strip()
            # 1) سؤال عن محافظة محددة مذكورة في البيانات
            for gov_name in cases_df["gov"].dropna().unique():
                if gov_name not in ["اليمن", "غير محدد", ""] and gov_name in q_clean:
                    sub = cases_df[cases_df["gov"] == gov_name]
                    tot_c = int(sub["count_clean"].sum())
                    tot_d = int(sub["deaths_clean"].sum())
                    by_d = sub.groupby(["district", "disease_ar"])["count_clean"].sum().reset_index()
                    txt = f"في **{gov_name}** تم رصد **{tot_c} حالة مشتبهة** و**{tot_d} وفاة** عبر **{sub['district'].nunique()} مديرية**."
                    fig = px.bar(by_d, x="district", y="count_clean", color="disease_ar", color_discrete_map=DISEASE_COLORS,
                                 labels={"district": "المديرية", "count_clean": "الحالات", "disease_ar": ""}, title=f"توزيع الحالات في {gov_name}")
                    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Cairo, Arial"))
                    return txt, fig

            # 2) أخطر المديريات
            if any(w in q_clean for w in ["أخطر", "مديريات", "أعلى", "اكثر", "أكثر"]):
                top5 = cases_df[~cases_df["district_code"].astype(str).str.upper().isin(PENDING_LOC_CODES)].groupby(["district", "gov"])["count_clean"].sum().reset_index().sort_values("count_clean", ascending=False).head(5)
                lines = [f"- **{r['district']} ({r['gov']})**: {int(r['count_clean'])} حالة" for _, r in top5.iterrows()]
                txt = "أعلى **5 مديريات** تسجيلاً للحالات المشتبهة حالياً:\n" + "\n".join(lines)
                fig = px.bar(top5, x="district", y="count_clean", color="gov", text="count_clean",
                             labels={"district": "المديرية", "count_clean": "الحالات", "gov": "المحافظة"}, title="المديريات الخمس الأكثر خطراً")
                fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Cairo, Arial"))
                return txt, fig

            # 3) الإسهال المائي / الكوليرا
            if any(w in q_clean for w in ["إسهال", "اسهال", "كوليرا"]):
                sub = cases_df[cases_df["disease"].astype(str).str.lower().isin(["awd", "cholera"])]
                by_d = sub.groupby(["district", "gov"])["count_clean"].sum().reset_index().sort_values("count_clean", ascending=False).head(8)
                txt = f"إجمالي حالات **الإسهال المائي (اشتباه كوليرا)** هو **{int(sub['count_clean'].sum())} حالة** و**{int(sub['deaths_clean'].sum())} وفاة** في **{sub['district'].nunique()} مديرية**."
                fig = px.bar(by_d, x="district", y="count_clean", color="gov", text="count_clean",
                             labels={"district": "المديرية", "count_clean": "الحالات", "gov": "المحافظة"}, title="توزيع الإسهال المائي حسب المديرية")
                fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Cairo, Arial"))
                return txt, fig

            # 4) الحصبة أو الوفيات
            if any(w in q_clean for w in ["حصبة", "وفيات", "وفاة"]):
                measles_df = cases_df[cases_df["disease"].astype(str).str.lower() == "measles"]
                tot_deaths_all = int(cases_df["deaths_clean"].sum())
                txt = (
                    f"• **حالات اشتباه الحصبة:** {int(measles_df['count_clean'].sum())} حالة موزعة على {measles_df['district'].nunique()} مديرية (تطلق تنبيهاً فورياً من أول حالة).\n"
                    f"• **إجمالي الوفيات المبلّغ عنها في النظام:** {tot_deaths_all} وفاة."
                )
                by_m = measles_df.groupby(["district", "gov"])["count_clean"].sum().reset_index().sort_values("count_clean", ascending=False)
                fig = px.bar(by_m, x="district", y="count_clean", color="gov", text="count_clean",
                             labels={"district": "المديرية", "count_clean": "الحالات", "gov": "المحافظة"}, title="حالات اشتباه الحصبة حسب المديرية") if not by_m.empty else None
                if fig:
                    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Cairo, Arial"))
                return txt, fig

            # 5) التنبيهات والأرشيف
            if any(w in q_clean for w in ["تنبيه", "أرشيف", "ارشيف", "إنذار"]):
                txt = (
                    f"• **التنبيهات النشطة بانتظار القرار:** {len(active_alerts)} تنبيه (منها {red_active_cnt} أحمر حرج).\n"
                    f"• **التنبيهات المعالجة في الأرشيف:** {len(archived_alerts)} تنبيه.\n"
                    f"• **بلاغات بانتظار تأكيد الموقع:** {len(pending_loc_alerts)} بلاغ."
                )
                return txt, None

            # 6) الملخص العام لتوزيع الأمراض
            by_dis = cases_df.groupby("disease_ar")["count_clean"].sum().reset_index().sort_values("count_clean", ascending=False)
            txt = f"إجمالي الحالات المشتبهة حالياً **{int(by_dis['count_clean'].sum())} حالة** عبر **{affected_dists} مديرية** موزعة كالتالي:"
            fig = px.pie(by_dis, names="disease_ar", values="count_clean", color="disease_ar",
                         color_discrete_map=DISEASE_COLORS, title="التوزيع النسبي للأمراض المرصودة")
            fig.update_layout(paper_bgcolor="white", font=dict(family="Cairo, Arial"))
            return txt, fig

        if question:
            ans_text, ans_chart = answer_live_query(question)
            st.session_state.chat_history.append({"q": question, "a": ans_text, "chart": ans_chart})

        if not st.session_state.chat_history:
            st.info("💡 اضغط على أحد الأزرار الخمسة أعلاه لتجربة «اسأل رادار» فوراً على بياناتك الحية.")

        for idx, item in enumerate(reversed(st.session_state.chat_history)):
            with st.chat_message("user"):
                st.write(item["q"])
            with st.chat_message("assistant"):
                st.markdown(item["a"])
                if item["chart"] is not None:
                    st.plotly_chart(item["chart"], use_container_width=True, key=f"chat_chart_{idx}", config={"displayModeBar": False})

    # ==========================================================================
    # التبويب 4: النشرة الوبائية اليومية (SitRep PDF)
    # ==========================================================================
    with tab4:
        st.subheader("📄 النشرة الوبائية اليومية التلقائية (WHO SitRep)")
        today_str = datetime.now().strftime("%Y-%m-%d")

        st.markdown(f"""
        <div class="section-card" style="border-right: 5px solid #1B4965;">
            <h4 style="margin-top:0; color:#0D2535;">ملخص تقرير الوضع الوبائي — {today_str}</h4>
            <ul>
                <li><b>إجمالي البلاغات المعالجة:</b> {len(df)} بلاغاً.</li>
                <li><b>إجمالي الحالات المشتبهة:</b> {int(cases_df['count_clean'].sum())} حالة في {affected_dists} مديرية.</li>
                <li><b>الوفيات المبلّغ عنها:</b> {int(cases_df['deaths_clean'].sum())} وفاة.</li>
                <li><b>التنبيهات النشطة:</b> {len(active_alerts)} تنبيه (بالإضافة إلى {len(archived_alerts)} تنبيه تمت معالجته في الأرشيف).</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        alerts_for_sitrep = active_alerts if active_alerts else all_valid_alerts
        alerts_rows_html = "".join([
            f"<tr><td>{a['label']}</td><td>{a['district']} ({a['gov']})</td><td>{a['disease']}</td><td>{a['count_display']}</td><td>{STATUS_LABELS.get(a['effective_status'], a['effective_status'])}</td></tr>"
            for a in alerts_for_sitrep
        ]) or "<tr><td colspan='5'>لا توجد تنبيهات نشطة حالياً</td></tr>"

        sitrep_html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>النشرة الوبائية اليومية - رادار سند ({today_str})</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
  body {{ font-family: 'Cairo', Arial, sans-serif; margin: 35px; color: #1e293b; line-height: 1.7; }}
  .header {{ background: linear-gradient(135deg, #0D2535, #1B4965); color: white; padding: 22px; border-radius: 10px; }}
  .kpis {{ display: flex; gap: 15px; margin: 20px 0; }}
  .kpi {{ flex: 1; background: #f8fafc; padding: 15px; border-radius: 8px; text-align: center; border-top: 4px solid #1b4965; border: 1px solid #e2e8f0; }}
  .kpi h2 {{ margin: 0; color: #0D2535; font-size: 28px; }}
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
    <div class="kpi"><h2>{len(active_alerts)}</h2><p>التنبيهات النشطة</p></div>
    <div class="kpi"><h2>{int(cases_df['deaths_clean'].sum())}</h2><p>الوفيات المبلّغ عنها</p></div>
    <div class="kpi"><h2>{affected_dists}</h2><p>المديريات المتأثرة</p></div>
  </div>
  <h2>أولاً: التنبيهات الوبائية والمديريات الأكثر خطراً</h2>
  <table>
    <tr><th>مستوى الخطر</th><th>المديرية (المحافظة)</th><th>المرض</th><th>الحالات</th><th>الحالة</th></tr>
    {alerts_rows_html}
  </table>
  <h2>ثانياً: التوصيات الميدانية الفورية</h2>
  <ul>
    <li>توجيه فرق الاستجابة السريعة للمديريات ذات التنبيه الأحمر للتحقق الميداني الفوري.</li>
    <li>توفير محاليل الإرواء واللقاحات حسب الأولوية الجغرافية الظاهرة في الجدول أعلاه.</li>
    <li>متابعة البلاغات التي تنتظر تأكيد الموقع والتنسيق مع مكاتب الصحة عبر نظام eIDEWS.</li>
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
