"""Centralized English, Urdu and Punjabi Shahmukhi interface strings."""
import config
TRANSLATIONS = {
"English": {
"nav_overview":"Overview","nav_farm":"Farm Profile","nav_climate":"Climate Intelligence","nav_rotation":"Crop Rotation","nav_assistant":"AI Farm Assistant","nav_dashboard":"Planning Dashboard",
"eyebrow":"CLIMATE INFORMED FARMING","hero":"Plan with evidence.\nUnderstand the limits.","intro":"A local decision-support workspace for Punjab farms, with farm profiles, climate records, rotation comparisons and indicative economics.","prototype":"Hackathon demonstration · evidence first","scope":"Available planning tools","districts":"Pilot districts","years":"Historical climate years","crops":"Catalog crops","capabilities":"A clearer view of what comes next","cap_intro":"One connected workspace for climate context, farm conditions and practical planning.","cap_climate":"Climate intelligence","cap_climate_desc":"Explore validated historical climate patterns for pilot districts.","cap_rotation":"Crop rotation planning","cap_rotation_desc":"Compare feasible rotation options using transparent constraints.","cap_assistant":"Local AI explanations","cap_assistant_desc":"The local assistant selects evidence statements, with deterministic summaries available offline.","readiness":"System readiness","readiness_intro":"Live checks from this device. No climate data or farm records are shown here.","database":"Local database","ollama":"Ollama service","model":"Selected model","python":"Python runtime","status_available":"Available","status_unavailable":"Unavailable","status_not_tested":"Not tested","local_only":"Local inference only · no cloud fallback","prototype_note":"Planning results use current evidence and saved module outputs. Economic scenarios are indicative. Rotation comparisons preserve abstentions when evidence is insufficient.","planned":"Planned module","planned_status":"Not started · planned module","go_back":"Choose another page in the sidebar to explore the project.","farm_title":"Your farm, when you’re ready","farm_desc":"This space will capture soil, irrigation and farm conditions to support relevant planning. No farmer records are collected in this foundation module.","climate_title":"Climate, with context","climate_desc":"The planned climate module will bring validated historical observations and forecasts into a district-level view. No live climate service is queried in M01.","rotation_title":"Explore resilient rotations","rotation_desc":"Compare the current rotation with feasible alternatives after crop knowledge, agronomic constraints and climate data are in place.","assistant_title":"Understand the numbers","assistant_desc":"Ask the local model to explain validated farm evidence. It does not calculate or recommend; deterministic explanations remain available offline.","dashboard_title":"Farm planning dashboard","dashboard_desc":"Review current farm, climate, rotation and economic evidence together. Missing or stale results remain clearly marked.","lang":"Language","status_label":"Development status"},
"اردو": {
"nav_overview":"جائزہ","nav_farm":"فارم پروفائل","nav_climate":"موسمیاتی معلومات","nav_rotation":"فصلوں کی گردش","nav_assistant":"اے آئی فارم معاون","nav_dashboard":"منصوبہ بندی ڈیش بورڈ",
"eyebrow":"موسمیاتی معلومات کے ساتھ کاشتکاری","hero":"بہتر فصلیں۔\nبہتر فیصلے۔","intro":"پنجاب میں پائیدار فصلوں کی منصوبہ بندی کے لیے کسانوں پر مرکوز فیصلہ سازی کا ابتدائی نمونہ۔","prototype":"ہیکاتھون کا نمونہ · تیاری جاری ہے","scope":"دستیاب منصوبہ بندی کے اوزار","districts":"ابتدائی اضلاع","years":"تاریخی موسمی سال","crops":"کیٹلاگ کی فصلیں","capabilities":"اگلے مراحل کی واضح جھلک","cap_intro":"موسمی حالات، فارم کی معلومات اور عملی منصوبہ بندی ایک جگہ۔","cap_climate":"موسمیاتی معلومات","cap_climate_desc":"منتخب اضلاع کے تصدیق شدہ تاریخی موسمی رجحانات۔","cap_rotation":"فصلوں کی گردش کی منصوبہ بندی","cap_rotation_desc":"واضح پابندیوں کے تحت قابل عمل فصلوں کے متبادل کا موازنہ۔","cap_assistant":"مقامی اے آئی وضاحت","cap_assistant_desc":"مقامی ماڈل حساب شدہ نتائج کو اردو یا انگریزی میں سمجھائے گا۔","readiness":"سسٹم کی تیاری","readiness_intro":"اس ڈیوائس سے تازہ جانچ۔ یہاں موسمی معلومات یا کسانوں کا ریکارڈ نہیں دکھایا جاتا۔","database":"مقامی ڈیٹابیس","ollama":"اویاما سروس","model":"منتخب ماڈل","python":"پائتھن ماحول","status_available":"دستیاب","status_unavailable":"دستیاب نہیں","status_not_tested":"جانچ نہیں ہوئی","local_only":"صرف مقامی انفرنس · کلاؤڈ متبادل نہیں","prototype_note":"منصوبہ بندی موجودہ شواہد اور محفوظ شدہ نتائج پر مبنی ہے۔ معاشی منظرنامے اشارتی ہیں۔ شواہد ناکافی ہوں تو فصل گردش کا نظام فیصلہ روک دیتا ہے۔","planned":"مجوزہ ماڈیول","planned_status":"شروع نہیں ہوا · مجوزہ ماڈیول","go_back":"دوسرے صفحات دیکھنے کے لیے سائڈبار استعمال کریں۔","farm_title":"آپ کا فارم، جب آپ تیار ہوں","farm_desc":"یہ حصہ مٹی، آبپاشی اور فارم کی معلومات جمع کرے گا۔ اس بنیادی ماڈیول میں کسانوں کا ریکارڈ جمع نہیں ہوتا۔","climate_title":"موسم، درست تناظر کے ساتھ","climate_desc":"موسمی ماڈیول تصدیق شدہ تاریخی مشاہدات اور پیش گوئیوں کو ضلع وار دکھائے گا۔ M01 میں کوئی موسمی سروس استعمال نہیں ہوتی۔","rotation_title":"پائیدار فصلوں کی گردش","rotation_desc":"فصلوں کی معلومات، زرعی پابندیاں اور موسمی ڈیٹا دستیاب ہونے کے بعد موجودہ گردش کا قابل عمل متبادل سے موازنہ کریں۔","assistant_title":"اعداد کو سمجھیں","assistant_desc":"مقامی ماڈل سے تصدیق شدہ فارم شواہد کی وضاحت پوچھیں۔ یہ حساب یا سفارش نہیں کرتا؛ آف لائن مقررہ وضاحت دستیاب رہتی ہے۔","dashboard_title":"مکمل معلومات کے ساتھ منصوبہ بندی","dashboard_desc":"فارم، موسم، فصل گردش اور معاشی شواہد ایک جگہ دیکھیں۔ نامکمل یا پرانے نتائج واضح رہیں گے۔","lang":"زبان","status_label":"تیاری کی حالت"}}
def t(language: str, key: str, fallback: str | None = None) -> str:
    language_id = canonical_language(language)
    dictionary = TRANSLATIONS[language_id]
    if key in dictionary:
        return dictionary[key]
    if fallback is not None:
        return fallback
    raise KeyError(f"Missing required {language_id} translation: {key}")

TRANSLATIONS["English"].update({
    "db_ready": "SQLite is ready (schema {version}).",
    "db_unavailable": "The local database is not ready. Check the configured runtime path and database file.",
    "db_incompatible": "Database schema {version} is not supported by this application.",
    "db_corrupt": "The database could not be read or failed its integrity check.",
    "ollama_running": "Ollama is responding on this device.",
    "ollama_unavailable": "Ollama is unavailable. Start the local Ollama service.",
    "ollama_timeout": "Ollama did not respond before the connection timeout.",
    "ollama_error": "Ollama responded with an unexpected or invalid result.",
    "model_ready": "{model} is installed and ready for local inference.",
    "model_missing": "{model} is not installed in Ollama yet.",
    "model_needs_server": "Start Ollama to check whether {model} is installed.",
    "python_ready": "Supported native Python runtime: {detail}.",
    "python_unavailable": "This app runs, but its native ARM64 CPython 3.11+ readiness target is not met: {detail}.",
})
TRANSLATIONS["اردو"].update({
    "db_ready": "SQLite تیار ہے (اسکیما {version})۔",
    "db_unavailable": "مقامی ڈیٹابیس تیار نہیں۔ منتخب راستے اور ڈیٹابیس فائل کی جانچ کریں۔",
    "db_incompatible": "ڈیٹابیس اسکیما {version} اس ایپ کے لیے معاون نہیں۔",
    "db_corrupt": "ڈیٹابیس پڑھا نہیں جا سکا یا اس کی صحت کی جانچ ناکام ہوئی۔",
    "ollama_running": "اویاما اس ڈیوائس پر جواب دے رہا ہے۔",
    "ollama_unavailable": "اویاما دستیاب نہیں۔ مقامی اویاما سروس شروع کریں۔",
    "ollama_timeout": "اویاما نے مقررہ وقت میں جواب نہیں دیا۔",
    "ollama_error": "اویاما نے غیر متوقع یا غلط جواب دیا۔",
    "model_ready": "{model} مقامی انفرنس کے لیے انسٹال اور تیار ہے۔",
    "model_missing": "{model} ابھی اویاما میں انسٹال نہیں۔",
    "model_needs_server": "{model} کی دستیابی جانچنے کے لیے اویاما شروع کریں۔",
    "python_ready": "معاون مقامی پائتھن ماحول: {detail}۔",
    "python_unavailable": "ایپ چل سکتی ہے، مگر مقامی ARM64 CPython 3.11+ کی شرط پوری نہیں: {detail}۔",
})

from ui.translations_pa import PUNJABI

TRANSLATIONS["pa"] = PUNJABI
TRANSLATIONS["پنجابی"] = PUNJABI
TRANSLATIONS["English"] = TRANSLATIONS["English"]
TRANSLATIONS["en"] = TRANSLATIONS["English"]
TRANSLATIONS["ur"] = TRANSLATIONS["اردو"]

_CLIMATE_EN = {
"climate_title":"Climate intelligence","climate_desc":"Explore historical climate exposure and a short-term forecast. These descriptions are not crop suitability assessments.",
"climate_location":"Location","climate_district":"Pilot district","climate_active_farm":"Use active farm location","climate_farm_context":"Active farm: {name} · {district}",
"climate_location_type":"Location type","climate_reference":"District reference point","climate_custom":"Farm custom coordinates","climate_coordinate":"Coordinates","climate_location_limit":"This point is a district or farm reference, not a guarantee of conditions at every field. District membership of custom coordinates has not been independently verified.",
"climate_external_privacy":"If you request external weather data, only coordinates and weather query parameters are sent to NASA POWER or Open-Meteo. Farm name, ID, budget and soil details are not sent.",
"climate_custom_consent":"I understand custom coordinates are sent to the selected weather provider when I load or refresh data.",
"climate_load":"Load historical data","climate_refresh":"Refresh historical data","climate_forecast_refresh":"Refresh 7-day forecast","climate_offline":"Offline / cached-data-only mode",
"climate_not_loaded":"Historical data have not been loaded. Choose a location and explicitly load data, or enable offline mode to use a verified district snapshot.",
"climate_historical":"Historical observations","climate_period":"Requested period","climate_coverage":"Valid daily coverage","climate_years":"Complete calendar years","climate_mean_rain":"Mean complete-year precipitation","climate_mean_temp":"Mean daily temperature","climate_of":"{count} of {expected} days","climate_year_count":"{count} complete years",
"climate_annual_precip":"Annual precipitation","climate_annual_temp":"Annual mean temperature","climate_monthly":"Monthly climatology","climate_monthly_precip":"Average complete-month precipitation","climate_monthly_temp":"Monthly mean temperature","climate_season":"Season exposure","climate_season_select":"Reporting window","climate_rabi":"Rabi · Nov 1–Apr 30 (following year)","climate_kharif":"Kharif · May 1–Oct 31",
"climate_assumption":"Prototype reporting period; descriptive only, not a verified crop calendar or eligibility rule.","climate_valid_seasons":"Complete seasons","climate_incomplete_seasons":"Incomplete boundary or data periods","climate_season_precip":"Complete-season precipitation","climate_no_complete_seasons":"No complete seasons are available for this window.",
"climate_forecast":"7-day forecast","climate_forecast_note":"Forecasts are model outputs, not historical observations or guaranteed future conditions.","climate_forecast_unavailable":"Forecast unavailable. Historical analysis remains available.","climate_forecast_stale":"Cached forecast is stale; refresh it when online.","climate_forecast_cached":"Cached forecast retrieved at {time}","climate_weather":"Condition","climate_tmax":"Maximum temperature","climate_tmin":"Minimum temperature","climate_rain":"Precipitation","climate_probability":"Maximum hourly precipitation probability",
"climate_quality":"Data quality and sources","climate_source":"NASA POWER daily Agroclimatology data","climate_retrieved":"Retrieved","climate_cache_status":"Data status","climate_cached":"Cached historical data","climate_fresh":"Freshly retrieved","climate_offline_status":"Offline verified snapshot","climate_refresh_failed":"Refresh failed; previously validated cached data were retained.","climate_unavailable":"Data unavailable","climate_invalid_cache":"Cache invalid","climate_days":"Expected / valid days","climate_units":"Provider units","climate_time_standard":"Historical dates use NASA Local Solar Time (LST), which differs from Pakistan Standard Time. Forecast dates use Asia/Karachi; the series are kept separate.",
"climate_missing":"Missing or invalid daily values","climate_limitations":"Point-based gridded data are descriptive historical exposure. They do not establish crop suitability, local field conditions, irrigation requirements or future outcomes.","climate_no_custom_cache":"This custom location has no verified offline dataset. Select its district reference explicitly to explore that point instead.",
"climate_january":"January","climate_february":"February","climate_march":"March","climate_april":"April","climate_may":"May","climate_june":"June","climate_july":"July","climate_august":"August","climate_september":"September","climate_october":"October","climate_november":"November","climate_december":"December",
"climate_clear":"Clear sky","climate_mainly_clear":"Mainly clear","climate_partly_cloudy":"Partly cloudy","climate_overcast":"Overcast","climate_fog":"Fog","climate_drizzle":"Drizzle","climate_rain_condition":"Rain or showers","climate_snow":"Snow","climate_thunderstorm":"Thunderstorm","climate_unknown_weather":"Unknown weather condition","climate_back":"Choose another page in the sidebar to explore the project."
}
TRANSLATIONS["English"]["nav_economics"] = "Farm Economics"
TRANSLATIONS["اردو"]["nav_economics"] = "فارم کی معاشیات"
TRANSLATIONS["پنجابی"]["nav_economics"] = "فارم دی معاشیات"
TRANSLATIONS["English"]["nav_voice"] = "Voice Assistant"
TRANSLATIONS["اردو"]["nav_voice"] = "آواز معاون"
TRANSLATIONS["پنجابی"]["nav_voice"] = "آواز مددگار"
_CLIMATE_UR = {
"climate_title":"موسمیاتی معلومات","climate_desc":"تاریخی موسمی صورتِ حال اور مختصر پیش گوئی دیکھیں۔ یہ فصل کی موزونیت کا جائزہ نہیں ہے۔","climate_location":"مقام","climate_district":"ابتدائی ضلع","climate_active_farm":"فعال فارم کا مقام استعمال کریں","climate_farm_context":"فعال فارم: {name} · {district}",
"climate_location_type":"مقام کی قسم","climate_reference":"ضلع کا حوالہ مقام","climate_custom":"فارم کے اپنے نقاط","climate_coordinate":"نقاط","climate_location_limit":"یہ ضلع یا فارم کا حوالہ مقام ہے، ہر کھیت کے حالات کی ضمانت نہیں۔ اپنے نقاط کا ضلع سے تعلق الگ سے تصدیق شدہ نہیں۔","climate_external_privacy":"بیرونی موسمی ڈیٹا مانگنے پر صرف نقاط اور موسم کے سوالی پیرامیٹر NASA POWER یا Open-Meteo کو بھیجے جاتے ہیں۔ فارم کا نام، شناخت، بجٹ اور مٹی کی تفصیل نہیں بھیجی جاتی۔","climate_custom_consent":"میں سمجھتا ہوں کہ ڈیٹا لوڈ یا تازہ کرنے پر اپنے نقاط موسمی سروس کو بھیجے جائیں گے۔",
"climate_load":"تاریخی ڈیٹا لوڈ کریں","climate_refresh":"تاریخی ڈیٹا تازہ کریں","climate_forecast_refresh":"سات روزہ پیش گوئی تازہ کریں","climate_offline":"آف لائن / محفوظ شدہ ڈیٹا کا طریقہ","climate_not_loaded":"تاریخی ڈیٹا لوڈ نہیں ہوا۔ مقام چن کر واضح طور پر ڈیٹا لوڈ کریں یا تصدیق شدہ ضلعی snapshot کے لیے آف لائن طریقہ چنیں۔","climate_historical":"تاریخی مشاہدات","climate_period":"درخواست کردہ مدت","climate_coverage":"درست روزانہ کوریج","climate_years":"مکمل تقویمی سال","climate_mean_rain":"مکمل سال کی اوسط بارش","climate_mean_temp":"روزانہ اوسط درجہ حرارت","climate_of":"{count} میں سے {expected} دن","climate_year_count":"{count} مکمل سال",
"climate_annual_precip":"سالانہ بارش","climate_annual_temp":"سالانہ اوسط درجہ حرارت","climate_monthly":"ماہانہ آب و ہوا کا خلاصہ","climate_monthly_precip":"مکمل مہینوں کی اوسط بارش","climate_monthly_temp":"ماہانہ اوسط درجہ حرارت","climate_season":"موسمی عرصے کی صورت حال","climate_season_select":"رپورٹ کا عرصہ","climate_rabi":"ربیع · یکم نومبر تا 30 اپریل (اگلے سال)","climate_kharif":"خریف · یکم مئی تا 31 اکتوبر","climate_assumption":"نمونے کا رپورٹنگ عرصہ؛ صرف وضاحتی، تصدیق شدہ فصل کیلنڈر یا اہلیت کا اصول نہیں۔","climate_valid_seasons":"مکمل موسم","climate_incomplete_seasons":"نامکمل سرحدی یا ڈیٹا کے عرصے","climate_season_precip":"مکمل موسم کی بارش","climate_no_complete_seasons":"اس عرصے کے لیے کوئی مکمل موسم دستیاب نہیں۔",
"climate_forecast":"سات روزہ پیش گوئی","climate_forecast_note":"یہ موسمی نمونے کی پیش گوئی ہے، تاریخی مشاہدہ یا مستقبل کی ضمانت نہیں۔","climate_forecast_unavailable":"پیش گوئی دستیاب نہیں۔ تاریخی تجزیہ جاری رہ سکتا ہے۔","climate_forecast_stale":"محفوظ پیش گوئی پرانی ہے؛ آن لائن ہو کر تازہ کریں۔","climate_forecast_cached":"محفوظ پیش گوئی کا وقت: {time}","climate_weather":"موسمی کیفیت","climate_tmax":"زیادہ سے زیادہ درجہ حرارت","climate_tmin":"کم سے کم درجہ حرارت","climate_rain":"بارش","climate_probability":"گھنٹہ وار امکانِ بارش کی زیادہ سے زیادہ قدر",
"climate_quality":"ڈیٹا کا معیار اور ماخذ","climate_source":"NASA POWER روزانہ زرعی موسمی ڈیٹا","climate_retrieved":"حاصل کیا گیا","climate_cache_status":"ڈیٹا کی حالت","climate_cached":"محفوظ تاریخی ڈیٹا","climate_fresh":"ابھی حاصل کیا گیا","climate_offline_status":"آف لائن تصدیق شدہ snapshot","climate_refresh_failed":"تازہ کاری ناکام ہوئی؛ پہلے سے تصدیق شدہ ڈیٹا محفوظ رہا۔","climate_unavailable":"ڈیٹا دستیاب نہیں","climate_invalid_cache":"محفوظ ڈیٹا درست نہیں","climate_days":"متوقع / درست دن","climate_units":"ماخذ کی اکائیاں","climate_time_standard":"تاریخی تاریخیں NASA مقامی شمسی وقت (LST) کے مطابق ہیں، جو پاکستان کے معیاری وقت سے مختلف ہے۔ پیش گوئی Asia/Karachi وقت کی ہے؛ دونوں سلسلے الگ رکھے گئے ہیں۔","climate_missing":"غائب یا غلط روزانہ قدریں","climate_limitations":"نقطہ جاتی gridded ڈیٹا تاریخی صورت حال کی وضاحت کرتا ہے۔ یہ فصل کی موزونیت، کھیت کے مقامی حالات، آبپاشی کی ضرورت یا مستقبل کے نتیجے ثابت نہیں کرتا۔","climate_no_custom_cache":"اس اپنے مقام کے لیے تصدیق شدہ آف لائن ڈیٹا نہیں۔ اس نقطے کے بجائے ضلع کا حوالہ مقام واضح طور پر منتخب کریں۔",
"climate_january":"جنوری","climate_february":"فروری","climate_march":"مارچ","climate_april":"اپریل","climate_may":"مئی","climate_june":"جون","climate_july":"جولائی","climate_august":"اگست","climate_september":"ستمبر","climate_october":"اکتوبر","climate_november":"نومبر","climate_december":"دسمبر","climate_clear":"صاف آسمان","climate_mainly_clear":"زیادہ تر صاف","climate_partly_cloudy":"جزوی ابر آلود","climate_overcast":"ابر آلود","climate_fog":"دھند","climate_drizzle":"بونداباندی","climate_rain_condition":"بارش یا پھوار","climate_snow":"برف باری","climate_thunderstorm":"گرج چمک کا طوفان","climate_unknown_weather":"نامعلوم موسمی کیفیت","climate_back":"دوسرے صفحات دیکھنے کے لیے سائڈبار منتخب کریں۔"
}
TRANSLATIONS["English"].update(_CLIMATE_EN)
TRANSLATIONS["اردو"].update(_CLIMATE_UR)
TRANSLATIONS["en"] = TRANSLATIONS["English"]
TRANSLATIONS["ur"] = TRANSLATIONS["اردو"]
_R1_CLIMATE = {
"en": {"climate_year_axis":"Year", "climate_coverage":"Coverage across required variables", "climate_parameter":"Parameter", "climate_expected_days":"Expected dates", "climate_received_days":"Provider dates received", "climate_valid_days":"Valid observations", "climate_coverage_pct":"Coverage %", "climate_first_date":"First valid date", "climate_last_date":"Last valid date", "climate_month_counts":"Monthly contributing periods", "climate_precip_month_years":"Complete precipitation month-years", "climate_temp_month_years":"Complete temperature month-years", "climate_received_dates_note":"Expected-date rows inserted during normalization are not counted as provider observations. Partial precipitation is shown as observed partial rainfall; complete-period totals require every expected day.", "climate_observed_precipitation":"Observed partial precipitation (mm)", "climate_complete_precipitation":"Complete precipitation total (mm)", "climate_forecast_fresh":"Forecast is within the configured freshness period.", "climate_forecast_stale":"Forecast is stale but still applies to upcoming Pakistan-local dates.", "climate_forecast_expired":"Forecast dates have passed and are hidden. Refresh when online.", "climate_forecast_probability_label":"Maximum daily precipitation probability", "climate_forecast_probability_help":"Open-Meteo daily maximum of hourly precipitation probability; this is not a guarantee of rain throughout the day.", "climate_refresh_degraded":"Refresh returned less complete data. The previously validated cached dataset was preserved.", "climate_refresh_degraded_snapshot":"Refresh returned less complete data. The more complete verified district snapshot was preserved.", "climate_provider_error":"The climate provider could not return a valid response. Existing verified data remain available."},
"ur": {"climate_year_axis":"سال", "climate_coverage":"تمام ضروری متغیروں کی کوریج", "climate_parameter":"پیرامیٹر", "climate_expected_days":"متوقع تاریخیں", "climate_received_days":"ماخذ سے موصول تاریخیں", "climate_valid_days":"درست مشاہدے", "climate_coverage_pct":"کوریج ٪", "climate_first_date":"پہلی درست تاریخ", "climate_last_date":"آخری درست تاریخ", "climate_month_counts":"ماہانہ شامل مدتیں", "climate_precip_month_years":"مکمل بارش والے ماہ-سال", "climate_temp_month_years":"مکمل درجہ حرارت والے ماہ-سال", "climate_received_dates_note":"معیار بندی میں شامل کی گئی متوقع تاریخیں ماخذ کے موصولہ مشاہدے نہیں گنی جاتیں۔ جزوی بارش مشاہدہ شدہ جزوی مقدار ہے؛ مکمل مدت کے مجموعے کے لیے ہر متوقع دن ضروری ہے۔", "climate_observed_precipitation":"مشاہدہ شدہ جزوی بارش (ملی میٹر)", "climate_complete_precipitation":"مکمل بارش کا مجموعہ (ملی میٹر)", "climate_forecast_fresh":"پیش گوئی مقررہ تازگی کی مدت کے اندر ہے۔", "climate_forecast_stale":"پیش گوئی پرانی ہے مگر پاکستان کے مقامی آنے والے دنوں پر لاگو ہوتی ہے۔", "climate_forecast_expired":"پیش گوئی کی تاریخیں گزر چکی ہیں اور انہیں چھپا دیا گیا ہے۔ آن لائن ہو کر تازہ کریں۔", "climate_forecast_probability_label":"دن کا زیادہ سے زیادہ امکانِ بارش", "climate_forecast_probability_help":"Open-Meteo میں روزانہ کے دوران فی گھنٹہ بارش کے امکان کی زیادہ سے زیادہ قدر؛ پورے دن بارش کی ضمانت نہیں۔", "climate_refresh_degraded":"تازہ ڈیٹا کم مکمل تھا؛ پہلے سے تصدیق شدہ کیش محفوظ رکھا گیا۔", "climate_refresh_degraded_snapshot":"تازہ ڈیٹا کم مکمل تھا؛ زیادہ مکمل تصدیق شدہ ضلعی اسنیپ شاٹ محفوظ رکھا گیا۔", "climate_provider_error":"موسمی ماخذ درست جواب نہ دے سکا۔ تصدیق شدہ موجودہ ڈیٹا محفوظ ہے۔"},
"pa": {"climate_year_axis":"سال", "climate_coverage":"سارے ضروری متغیراں دی کوریج", "climate_parameter":"پیرامیٹر", "climate_expected_days":"متوقع تاریخاں", "climate_received_days":"ماخذ توں ملیاں تاریخاں", "climate_valid_days":"درست مشاہدے", "climate_coverage_pct":"کوریج ٪", "climate_first_date":"پہلی درست تاریخ", "climate_last_date":"آخری درست تاریخ", "climate_month_counts":"مہینے دے شامل عرصے", "climate_precip_month_years":"پوری بارش والے مہینہ-سال", "climate_temp_month_years":"پورے درجہ حرارت والے مہینہ-سال", "climate_received_dates_note":"معیار بندی وچ پائیاں متوقع تاریخاں نوں ماخذ دے موصول مشاہدے نئیں گنیا جاندا۔ جزوی بارش مشاہدہ شدہ جزوی مقدار اے؛ پورے عرصے دے جوڑ لئی ہر متوقع دن ضروری اے۔", "climate_observed_precipitation":"مشاہدہ شدہ جزوی بارش (ملی میٹر)", "climate_complete_precipitation":"پورے عرصے دی بارش (ملی میٹر)", "climate_forecast_fresh":"پیش گوئی مقررہ تازگی دے وقت اندر اے۔", "climate_forecast_stale":"پیش گوئی پرانی اے پر پاکستان دے مقامی اگلے دناں لئی لاگو اے۔", "climate_forecast_expired":"پیش گوئی دیاں تاریخاں لنگھ گئیاں نیں تے اوہ لکائیاں گئیاں نیں؛ آن لائن ہو کے تازہ کرو۔", "climate_forecast_probability_label":"دن دا ودھ توں ودھ امکانِ بارش", "climate_forecast_probability_help":"Open-Meteo وچ روزانہ فی گھنٹہ بارش دے امکان دی سب توں ودھ قدر؛ ایہہ پورے دن بارش دی ضمانت نئیں۔", "climate_refresh_degraded":"تازہ ڈیٹا گھٹ مکمل سی؛ پہلاں دا تصدیق شدہ کیش محفوظ رکھیا۔", "climate_refresh_degraded_snapshot":"تازہ ڈیٹا گھٹ مکمل سی؛ ودھ مکمل تصدیق شدہ ضلعی سنیپ شاٹ محفوظ رکھیا۔", "climate_provider_error":"موسمی ماخذ درست جواب نئیں دے سکیا۔ تصدیق شدہ موجودہ ڈیٹا محفوظ اے."}
}
for _lang, _values in _R1_CLIMATE.items():
    TRANSLATIONS[_lang].update(_values)
for _lang, _value in {
    "en":"Provider refresh failed; the verified district snapshot is in use.",
    "ur":"ماخذ سے تازہ کاری ناکام؛ تصدیق شدہ ضلعی snapshot استعمال ہو رہا ہے۔",
    "pa":"ماخذ توں تازہ کاری ناکام؛ تصدیق شدہ ضلعی snapshot ورتیا جاندا اے۔",
}.items():
    TRANSLATIONS[_lang]["climate_snapshot_fallback"] = _value
for _lang, _value in {
    "en":"This valid dataset is incomplete. Coverage and partial periods are shown; no missing observations were filled.",
    "ur":"یہ درست مگر نامکمل ڈیٹا ہے۔ کوریج اور جزوی مدتیں دکھائی گئی ہیں؛ غائب مشاہدے پُر نہیں کیے گئے۔",
    "pa":"ایہہ درست پر نامکمل ڈیٹا اے۔ کوریج تے جزوی عرصے وکھائے نیں؛ غائب مشاہدے نئیں بھرے۔",
}.items():
    TRANSLATIONS[_lang]["climate_incomplete_dataset"] = _value
LANGUAGE_LABELS = {"en": "English", "ur": "اردو", "pa": "پنجابی"}


def canonical_language(language: str) -> str:
    aliases = {"English": "en", "اردو": "ur", "پنجابی": "pa", "en": "en", "ur": "ur", "pa": "pa"}
    try:
        return aliases[language]
    except KeyError as exc:
        raise ValueError(f"Unsupported language identifier: {language}") from exc


def is_rtl(language: str) -> bool:
    return canonical_language(language) in {"ur", "pa"}

DISTRICT_NAMES = {
    "Sheikhupura": "شیخوپورہ",
    "Faisalabad": "فیصل آباد",
    "Bahawalpur": "بہاولپور",
}

def district_names(names: tuple[str, ...], language: str) -> tuple[str, ...]:
    if canonical_language(language) in {"ur", "pa"}:
        if canonical_language(language) == "pa":
            names_pa = {"Sheikhupura": "شیخوپورہ", "Faisalabad": "فیصل آباد", "Bahawalpur": "بہاولپور"}
            return tuple(names_pa.get(name, name) for name in names)
        return tuple(DISTRICT_NAMES.get(name, name) for name in names)
    return names

def district_label(district_id: str, language: str) -> str:
    name = config.PILOT_DISTRICTS.get(district_id, district_id)
    return district_names((name,), language)[0]

def crop_label(crop_id: str, language: str) -> str:
    english = config.CROP_OPTIONS.get(crop_id, crop_id)
    key = "crop_" + crop_id
    return t(language, key)

_FARM_EN = {
"farm_title":"Your farm profile","farm_desc":"Tell us about your farm to personalize future recommendations.",
"farm_saved":"Saved farms","farm_choose":"Select a farm","farm_name_label":"Farm name","farm_acres":"acres",
"farm_choose_district":"Choose a district","farm_choose_season":"Choose a season",
"farm_draft_discard_warning":"You have unsaved changes. Load “{name}” and discard this draft?",
"farm_discard_draft":"Discard draft and load farm","farm_keep_draft":"Keep editing draft",
"farm_new_label":"a new farm profile",
"farm_editing_profile":"Editing {name} (ID …{short_id}).",
"farm_draft_preserved":"The current draft remains attached to {name}; the list selection changed to {selected}.",
"farm_active":"Active farm","farm_is_active":"This is your active farm.","farm_set_active":"Set as active",
"farm_active_changed":"Active farm updated.","farm_edit":"Edit selected farm","farm_new":"Create new farm",
"farm_delete":"Delete selected farm","farm_delete_confirm":"Delete “{name}”? This cannot be undone.",
"farm_confirm_delete":"Confirm delete","farm_cancel_delete":"Keep farm","farm_deleted":"Farm profile deleted.",
"farm_empty":"No farm profiles yet. Create one to save your farm information.","farm_create_heading":"Create a farm profile",
"farm_update_heading":"Edit farm profile","farm_general":"General information","farm_district":"Pilot district",
"farm_acreage":"Farm acreage (acres)","farm_acreage_help":"Enter a positive number. Fractions are supported.",
"farm_location_mode":"Location detail","location_district_default":"District-level location",
"location_custom_coordinates":"Custom coordinates","farm_location_help":"District-level climate information is a regional reference, not the exact farm location.",
"farm_location_warning":"Check that the selected district matches these coordinates. District membership is not verified.",
"farm_latitude":"Latitude (decimal degrees)","farm_longitude":"Longitude (decimal degrees)",
"farm_agriculture":"Agricultural conditions","farm_previous_crop":"Previous crop","farm_other_crop":"Describe the other crop",
"farm_next_season":"Upcoming season","season_rabi":"Rabi (winter season)","season_kharif":"Kharif (summer/monsoon season)",
"farm_irrigation":"Irrigation access","irrigation_rainfed":"Rainfed: primarily dependent on rainfall",
"irrigation_limited":"Limited: irrigation available but constrained","irrigation_reliable":"Reliable: regular irrigation access","irrigation_unknown":"Unknown: not established",
"farm_soil":"Soil texture","soil_sandy":"Sandy","soil_loamy":"Loamy","soil_clayey":"Clayey","soil_unknown":"Unknown",
"farm_budget_soil":"Budget and soil information","farm_budget_help":"Total PKR available for the whole farm for one upcoming season; this is not a per-acre budget.",
"farm_budget":"Total seasonal farm budget (PKR)","farm_ph":"Soil-test pH (optional)","farm_ph_help":"Enter a measured soil-test result only. Leave blank if unknown.",
"farm_save":"Save farm profile","farm_update":"Update farm profile","farm_cancel_edit":"Cancel / reset form",
"farm_updated":"Farm profile updated.","farm_saved_success":"Farm profile saved.","farm_missing":"This farm profile no longer exists. Reload the page and try again.",
"farm_db_error":"Farm information could not be saved or loaded. Check local database access and try again.",
"farm_budget_per_acre":"Calculated total budget per acre: PKR {value}. This is not a crop cost or profitability estimate.",
"field_farm_name":"Farm name","field_district_id":"District","field_acreage":"Acreage","field_previous_crop":"Previous crop",
"field_location_mode":"Location mode","validation_location_mode":"Choose district-level or custom coordinates.",
"field_previous_crop_other":"Other crop","field_next_season":"Season","field_irrigation_access":"Irrigation","field_soil_texture":"Soil texture",
"field_seasonal_budget_pkr":"Budget","field_soil_ph":"Soil pH","field_coordinates":"Coordinates","field_latitude":"Latitude","field_longitude":"Longitude",
"validation_farm_name":"Enter a non-empty name of at most 80 characters.","validation_district_id":"Select an approved district.",
"validation_acreage":"Enter a finite acreage greater than zero.","validation_previous_crop":"Select a supported crop.",
"validation_previous_crop_other":"Provide a description of at most 100 characters.","validation_next_season":"Select rabi or kharif.",
"validation_irrigation_access":"Select an irrigation option.","validation_soil_texture":"Select a soil texture.",
"validation_seasonal_budget_pkr":"Enter a whole, nonnegative PKR amount.","validation_soil_ph":"Enter a measured pH from 0 to 14 or leave blank.",
"validation_coordinates":"Provide a valid coordinate pair within the approximate Punjab envelope.",
"crop_wheat":"Wheat","crop_chickpea":"Chickpea","crop_mustard":"Mustard","crop_rice":"Rice","crop_maize":"Maize","crop_mung_bean":"Mung bean","crop_fallow":"Fallow / No previous crop","crop_other":"Other","crop_unknown":"Unknown",
"overview_active_farm":"Active farm","overview_no_active_farm":"No active farm selected yet. This is normal until you create a farm profile.",
}
_FARM_UR = {
"farm_title":"آپ کا فارم پروفائل","farm_desc":"مستقبل کی رہنمائی کو آپ کے فارم کے مطابق بنانے کے لیے معلومات درج کریں۔",
"farm_saved":"محفوظ شدہ فارمز","farm_choose":"فارم منتخب کریں","farm_name_label":"فارم کا نام","farm_acres":"ایکڑ",
"farm_choose_district":"ضلع منتخب کریں","farm_choose_season":"موسم منتخب کریں",
"farm_draft_discard_warning":"آپ کی تبدیلیاں محفوظ نہیں ہوئیں۔ کیا “{name}” کھول کر یہ مسودہ ختم کریں؟",
"farm_discard_draft":"مسودہ ختم کرکے فارم کھولیں","farm_keep_draft":"مسودے میں ترمیم جاری رکھیں",
"farm_new_label":"نیا فارم پروفائل",
"farm_editing_profile":"{name} میں ترمیم جاری ہے (شناخت …{short_id})۔",
"farm_draft_preserved":"موجودہ مسودہ {name} کے ساتھ محفوظ ہے؛ فہرست میں {selected} منتخب ہوگیا ہے۔",
"farm_active":"فعال فارم","farm_is_active":"یہ آپ کا فعال فارم ہے۔","farm_set_active":"فعال فارم بنائیں",
"farm_active_changed":"فعال فارم تبدیل ہوگیا۔","farm_edit":"منتخب فارم میں ترمیم","farm_new":"نیا فارم بنائیں",
"farm_delete":"منتخب فارم حذف کریں","farm_delete_confirm":"“{name}” حذف کریں؟ یہ عمل واپس نہیں ہوسکتا۔",
"farm_confirm_delete":"حذف کی تصدیق","farm_cancel_delete":"فارم محفوظ رکھیں","farm_deleted":"فارم پروفائل حذف ہوگیا۔",
"farm_empty":"ابھی کوئی فارم پروفائل نہیں۔ اپنی معلومات محفوظ کرنے کے لیے نیا فارم بنائیں۔","farm_create_heading":"فارم پروفائل بنائیں",
"farm_update_heading":"فارم پروفائل میں ترمیم","farm_general":"عمومی معلومات","farm_district":"ابتدائی ضلع",
"farm_acreage":"فارم کا رقبہ (ایکڑ)","farm_acreage_help":"صفر سے زیادہ عدد درج کریں۔ اعشاری رقبہ درست ہے۔",
"farm_location_mode":"مقام کی تفصیل","location_district_default":"ضلع کی سطح کا مقام",
"location_custom_coordinates":"اپنے نقاط درج کریں","farm_location_help":"ضلع کی موسمی معلومات علاقائی حوالہ ہیں، عین فارم کا مقام نہیں۔",
"farm_location_warning":"یقینی بنائیں کہ منتخب ضلع اور نقاط اسی فارم کے ہیں۔ ضلع کے اندر مقام کی تصدیق نہیں ہوتی۔",
"farm_latitude":"عرض بلد (اعشاری درجے)","farm_longitude":"طول بلد (اعشاری درجے)",
"farm_agriculture":"زرعی حالات","farm_previous_crop":"پچھلی فصل","farm_other_crop":"دوسری فصل کی وضاحت",
"farm_next_season":"آنے والا موسم","season_rabi":"ربیع (سردیوں کا موسم)","season_kharif":"خریف (گرمی/مون سون کا موسم)",
"farm_irrigation":"آبپاشی کی دستیابی","irrigation_rainfed":"بارانی: زیادہ تر بارش پر انحصار","irrigation_limited":"محدود: آبپاشی دستیاب مگر محدود","irrigation_reliable":"قابلِ اعتماد: باقاعدہ آبپاشی","irrigation_unknown":"نامعلوم: ابھی تعین نہیں ہوا",
"farm_soil":"مٹی کی ساخت","soil_sandy":"ریتلی","soil_loamy":"میرا","soil_clayey":"چکنی","soil_unknown":"نامعلوم",
"farm_budget_soil":"بجٹ اور مٹی کی معلومات","farm_budget_help":"اگلے ایک موسم کے لیے پورے فارم کا کل دستیاب بجٹ؛ یہ فی ایکڑ بجٹ نہیں ہے۔",
"farm_budget":"پورے موسم کا فارم بجٹ (روپے)","farm_ph":"مٹی کی جانچ کا pH (اختیاری)","farm_ph_help":"صرف مٹی کی جانچ کا ناپا ہوا نتیجہ درج کریں۔ نامعلوم ہو تو خالی چھوڑیں۔",
"farm_save":"فارم پروفائل محفوظ کریں","farm_update":"فارم پروفائل اپ ڈیٹ کریں","farm_cancel_edit":"منسوخ / فارم صاف کریں",
"farm_updated":"فارم پروفائل اپ ڈیٹ ہوگیا۔","farm_saved_success":"فارم پروفائل محفوظ ہوگیا۔","farm_missing":"یہ فارم اب موجود نہیں۔ صفحہ تازہ کرکے دوبارہ کوشش کریں۔",
"farm_db_error":"فارم کی معلومات محفوظ یا حاصل نہیں ہوسکیں۔ مقامی ڈیٹابیس کی رسائی دیکھ کر دوبارہ کوشش کریں۔",
"farm_budget_per_acre":"حساب شدہ فی ایکڑ کل بجٹ: {value} روپے۔ یہ فصل کی لاگت یا منافع کا اندازہ نہیں۔",
"field_farm_name":"فارم کا نام","field_district_id":"ضلع","field_acreage":"رقبہ","field_previous_crop":"پچھلی فصل",
"field_location_mode":"مقام کی قسم","validation_location_mode":"ضلع کی سطح یا اپنے نقاط منتخب کریں۔",
"field_previous_crop_other":"دوسری فصل","field_next_season":"موسم","field_irrigation_access":"آبپاشی","field_soil_texture":"مٹی کی ساخت",
"field_seasonal_budget_pkr":"بجٹ","field_soil_ph":"مٹی کا pH","field_coordinates":"مقام کے نقاط","field_latitude":"عرض بلد","field_longitude":"طول بلد",
"validation_farm_name":"80 حروف تک غیر خالی نام درج کریں۔","validation_district_id":"منظور شدہ ضلع منتخب کریں۔",
"validation_acreage":"صفر سے بڑا درست رقبہ درج کریں۔","validation_previous_crop":"فہرست سے فصل منتخب کریں۔",
"validation_previous_crop_other":"100 حروف تک وضاحت درج کریں۔","validation_next_season":"ربیع یا خریف منتخب کریں۔",
"validation_irrigation_access":"آبپاشی کی دستیابی منتخب کریں۔","validation_soil_texture":"مٹی کی ساخت منتخب کریں۔",
"validation_seasonal_budget_pkr":"پورے روپے کی غیر منفی رقم درج کریں۔","validation_soil_ph":"0 سے 14 تک ناپا ہوا pH درج کریں یا خالی چھوڑیں۔",
"validation_coordinates":"تقریباً پنجاب کی حدود میں درست جوڑا درج کریں۔",
"crop_wheat":"گندم","crop_chickpea":"چنا","crop_mustard":"سرسوں","crop_rice":"چاول","crop_maize":"مکئی",
"crop_mung_bean":"مونگ","crop_fallow":"خالی زمین","crop_other":"دیگر","crop_unknown":"نامعلوم",
"overview_active_farm":"فعال فارم","overview_no_active_farm":"ابھی کوئی فعال فارم منتخب نہیں۔ فارم پروفائل بنانے تک یہ معمول کی بات ہے۔",
}
TRANSLATIONS["English"].update(_FARM_EN)
TRANSLATIONS["اردو"].update(_FARM_UR)

_KNOWLEDGE_EN = {
"brand_tagline":"Farm planning, made clearer","navigation":"Navigation","module_caption":"M01–M09 · Local evidence and planning tools",
"knowledge_library":"Crop Knowledge Library","knowledge_intro":"Source-backed agricultural information and its limits. This library does not rank crops.","knowledge_season":"MVP season","knowledge_windows":"Documented planting window","knowledge_temperature":"Temperature information","knowledge_water":"Water information","knowledge_soil":"Soil information","knowledge_evidence":"Evidence status","knowledge_unavailable":"Reliable information is unavailable","knowledge_source":"Sources","knowledge_not_ranking":"This library does not rank crops.","temperature_maize":"Punjab manual: germination optimum {germ_min}–{germ_max} °C; daytime development {day_min}–{day_max} °C and nighttime {night_min}–{night_max} °C. The note above {above} °C is not a universal forecast cutoff.","evidence_sourced":"Sourced","evidence_derived":"Derived","evidence_prototype_assumption":"Prototype scope assumption","evidence_unavailable":"Unavailable","water_total_crop_need":"Total crop water need (not rainfall or irrigation estimate)","water_transfer_limit":"FAO indicative global estimate; not Punjab-specific, rainfall or irrigation requirement.","soil_unknown_note":"Reliable soil compatibility evidence is unavailable.","rotation_note":"Limited rotation knowledge; no score or prohibition is applied.","knowledge_et":"Measured crop evapotranspiration (ET)","knowledge_window_scope":"This published period applies only to the stated region/variety; confirm current local advice.","season_Rabi":"Rabi","season_Kharif":"Kharif","season_spring":"Spring"}
_KNOWLEDGE_UR = {
"brand_tagline":"کھیتی باڑی کی منصوبہ بندی، آسان انداز میں","navigation":"صفحے","module_caption":"M01–M09 · مقامی ثبوت اور منصوبہ بندی کے اوزار",
"knowledge_library":"فصلوں کی زرعی معلومات","knowledge_intro":"ماخذ پر مبنی زرعی معلومات اور ان کی حدود۔ یہ لائبریری فصلوں کی درجہ بندی نہیں کرتی۔","knowledge_season":"نمونے کا موسم","knowledge_windows":"دستاویزی کاشت کا وقت","knowledge_temperature":"درجہ حرارت دی معلومات","temperature_maize":"پنجاب دے دستی وِچ بیج اُگن دا مناسب درجہ {germ_min}–{germ_max} °C، دن دے ویلے {day_min}–{day_max} °C تے رات {night_min}–{night_max} °C درج اے۔ {above} °C توں اُتے والی گل عام پیش گوئی حد نئیں۔","knowledge_water":"پانی دی معلومات","knowledge_soil":"مٹی دی معلومات","knowledge_evidence":"ثبوت دی قسم","knowledge_unavailable":"قابلِ اعتماد معلومات دستیاب نئیں","knowledge_source":"ماخذ","knowledge_not_ranking":"ایہہ لائبریری فصلوں دی درجہ بندی نئیں کردی۔","evidence_sourced":"ماخذ نال ثابت","evidence_derived":"حساب نال کڈھیا","evidence_prototype_assumption":"نمونے دی حد","evidence_unavailable":"دستیاب نئیں","water_total_crop_need":"کل فصل پانی (بارش یا آبپاشی دا اندازہ نئیں)","water_transfer_limit":"FAO دا عمومی اندازہ اے؛ پنجاب لئی خاص نئیں، بارش یا آبپاشی دی مقدار نئیں۔","soil_unknown_note":"مٹی دی موافقت دا معتبر ثبوت نئیں۔","rotation_note":"فصل دی واری بارے محدود معلومات؛ کوئی اسکور یا روک لاگو نئیں۔","knowledge_et":"تجربے وچ ناپی گئی فصل دی تبخیر تے تعرق (ET)","knowledge_window_scope":"ایہہ وقت درج علاقے/قسم لئی اے؛ مقامی تازہ ہدایت دی تصدیق کرو۔","season_Rabi":"ربیع","season_Kharif":"خریف","season_spring":"بہار"}
TRANSLATIONS["English"].update(_KNOWLEDGE_EN)
TRANSLATIONS["اردو"].update(_KNOWLEDGE_UR)

_ROTATION_EN = {
"rotation_plan_title":"Plan your next crop","rotation_plan_intro":"Compare documented crop information and historical exposure. This local decision-support prototype does not establish crop suitability.",
"rotation_need_farm":"Choose an active farm to see its saved planning context. No sample farmer is created for you.","rotation_open_farm":"Open Farm Profile","rotation_farm_summary":"Active farm context","rotation_no_active":"No active farm is selected. Your crop knowledge library is still available below.",
"rotation_crop_library":"Crop Knowledge Library","rotation_candidate_scope":"Current application scope","rotation_candidates":"Candidate crops","rotation_rabi_scope":"Wheat, chickpea and mustard are included in the Rabi MVP comparison scope.","rotation_kharif_scope":"Rice, maize and mung bean are included in the Kharif MVP comparison scope.","rotation_scope_only":"Scope inclusion is an application boundary, not a conclusion that another crop is agronomically unsuitable.",
"rotation_previous_crop":"Previous crop","rotation_other_crop":"Other (farmer description)","rotation_previous_unknown":"Unknown previous crop","rotation_intended_crop":"Intended next crop / planned crop","rotation_not_decided":"Not decided","rotation_season":"Upcoming season","rotation_irrigation":"Irrigation access","rotation_soil":"Soil texture","rotation_ph":"Measured soil pH","rotation_acreage":"Farm area (acres)","rotation_budget":"Total seasonal budget (PKR)","rotation_budget_per_acre":"Available budget per acre (not production cost)",
"rotation_mode":"Comparison mode","rotation_evidence_mode":"Evidence-first (default)","rotation_scenario_mode":"Hypothetical scenario comparison","rotation_evidence_default":"Evidence-first is the default. Documented facts remain descriptive; unsupported numerical suitability ranking is unavailable.","rotation_compare":"Compare crops","rotation_rerun":"Run comparison again","rotation_result_stale":"This comparison is stale because a farm or comparison input changed. Run it again to refresh the result.",
"rotation_baseline":"Intended baseline","rotation_alternative":"Alternative","rotation_transition":"Transition","rotation_out_of_scope":"Your intended crop is outside the current seasonal MVP scope. It has not been replaced; comparison ranking is withheld until the scope conflict is resolved.","rotation_not_decided_note":"No intended crop was selected. Candidates are shown without inventing a baseline.","rotation_unknown_previous_note":"Previous crop is unknown or described as other; history-dependent rotation assessment remains unresolved.",
"rotation_status_evidence":"Evidence-first comparison available; no numerical suitability ranking is authorized by the current catalog.","rotation_status_unavailable":"Ranking unavailable","rotation_status_scenario":"Conditional hypothetical comparison","rotation_status_leader":"Scenario leader under these assumptions","rotation_status_no_leader":"No clear scenario leader","rotation_status_sensitive":"Scenario result is sensitive to tested assumptions","rotation_abstention":"Why ranking is unavailable","rotation_next_steps":"Useful next steps","rotation_next_soil":"Consider obtaining a measured soil test if soil information is needed.","rotation_next_water":"Confirm local irrigation availability; this comparison does not estimate water volumes.","rotation_next_adviser":"For field-specific advice, consult a local agricultural extension officer.","rotation_next_economics":"Open Farm Economics to calculate crop costs, revenue, and profit.",
"rotation_factor_climate":"Climate exposure","rotation_factor_water":"Water","rotation_factor_soil":"Soil","rotation_factor_profitability":"Profitability","rotation_factor_rotation":"Rotation","rotation_factors":"Factor comparison","rotation_score":"Scenario score (0–100)","rotation_scenario_index":"Conditional scenario index","rotation_weight":"Original weight","rotation_contribution":"Weighted contribution","rotation_comparable_factors":"Common factor set","rotation_evaluated_coverage":"Evaluated weight coverage","rotation_sourced_coverage":"Sourced computational coverage","rotation_hypothetical_coverage":"Hypothetical coverage","rotation_not_sourced":"No sourced numerical computation is authorized.","rotation_profit_unavailable":"Calculated separately on the Farm Economics page.","rotation_score_unavailable":"Unavailable — not treated as zero","rotation_descriptive_only":"Descriptive evidence only; no numerical score is permitted.","rotation_no_common":"Candidates do not share enough valid factors to compare fairly.","rotation_essential_missing":"A required essential scenario factor is missing.","rotation_coverage_low":"Shared evaluated weight is below the prototype's 60% policy threshold.","rotation_climate_required":"A matching historical climate dataset is required for a climate-informed scenario comparison.",
"rotation_climate_context":"Historical climate context","rotation_climate_missing":"No matching offline historical dataset is available for this location. No district data were substituted.","rotation_use_district":"Use an explicit district-reference comparison for climate context","rotation_district_limitation":"This uses the published district reference point, not your exact farm coordinates. Your saved farm location is unchanged.","rotation_climate_dataset":"Dataset","rotation_climate_location":"Selected location","rotation_location_type":"Location type","rotation_climate_period":"Historical period","rotation_retrieved":"Retrieved","rotation_source":"Data source","rotation_historical_coverage":"All-required-variable coverage","rotation_reporting_window":"Descriptive reporting window","rotation_complete_periods":"Complete periods","rotation_historical_rain":"Mean complete-period precipitation (mm)","rotation_historical_temp":"Mean complete-period temperature (°C)","rotation_reporting_limit":"Prototype reporting window only; not a universal crop calendar or suitability threshold.",
"rotation_demo_enable":"Activate synthetic demonstration assumptions","rotation_demo_title":"Synthetic preference demonstration","rotation_demo_notice":"These synthetic values demonstrate arithmetic only. They are not sourced facts, crop-performance measurements or validated suitability values for Punjab.","rotation_ack":"I understand that these scores are hypothetical preferences, not evidence of crop suitability or a planting recommendation.","rotation_assumptions":"Inspect and edit scenario assumptions","rotation_use_score":"Use this hypothetical value","rotation_assumption_provenance":"Provenance: synthetic demo / user-editable","rotation_scenario_values":"Scenario values","rotation_scenario_required":"Enable the demonstration assumptions and acknowledge their hypothetical nature before numerical results are calculated.","rotation_results_hypothetical":"Hypothetical comparison — not a validated agricultural recommendation.","rotation_sensitivity":"Sensitivity check","rotation_sensitivity_policy":"One-at-a-time ±{points} point changes were tested across {count} values. This is not an exhaustive uncertainty analysis.","rotation_sensitivity_changed":"The scenario leader changed or became unclear under tested small assumption changes. Do not treat the initial ordering as robust.","rotation_sensitivity_stable":"No leader change was observed in the tested one-at-a-time perturbations; this is not scientific confidence.","rotation_near_tie":"Leading scenario values are within the prototype's {points}-point near-tie display margin.","rotation_tie":"Candidates are tied under the displayed assumptions; identifier order is for stable presentation only.",
"rotation_source_facts":"Documented agricultural information","rotation_family":"Documented crop family","rotation_no_pair_rule":"No validated candidate-pair restriction is established.","rotation_pair_context":"Documented rotation context (not a quantified benefit)","rotation_mvp_included":"Included in MVP seasonal scope","rotation_mvp_excluded":"Outside current MVP application scope","rotation_no_suitability":"No crop suitability conclusion is made.","rotation_export":"Download privacy-reduced structured result","rotation_export_note":"Reduced sharing output is not anonymous. Numeric results may still be sensitive; use synthetic profiles for public research.","rotation_error":"The comparison could not be completed from the available local data. Review the inputs and try again.","rotation_stale":"Comparison needs refresh","rotation_decision_support":"Decision-support prototype; not a substitute for local agronomic advice.","rotation_missing_pH":"Not supplied","rotation_irrigation_rainfed":"Rainfed","rotation_irrigation_limited":"Limited","rotation_irrigation_reliable":"Reliable","rotation_irrigation_unknown":"Unknown","rotation_soil_sandy":"Sandy","rotation_soil_loamy":"Loamy","rotation_soil_clayey":"Clayey","rotation_soil_unknown":"Unknown"
}
_ROTATION_UR = {
"rotation_plan_title":"اگلی فصل کا منصوبہ","rotation_plan_intro":"دستاویزی فصل دی معلومات تے تاریخی موسم دا موازنہ کرو۔ ایہہ مقامی فیصلہ سازی دا نمونہ فصل دی موزونیت ثابت نئیں کردا۔",
"rotation_need_farm":"محفوظ شدہ فارم دی معلومات ویکھن لئی اک فعال فارم چنو۔ تہاڈے لئی فرضی کسان نئیں بنایا جائے گا۔","rotation_open_farm":"فارم پروفائل کھولو","rotation_farm_summary":"فعال فارم دی معلومات","rotation_no_active":"کوئی فعال فارم نئیں چنیا۔ تھلے فصل دی معلومات والی لائبریری فیر وی موجود اے۔",
"rotation_crop_library":"فصل دی زرعی معلومات","rotation_candidate_scope":"موجودہ ایپلی کیشن دا دائرہ","rotation_candidates":"موازنہ دیاں فصلیں","rotation_rabi_scope":"ربیع دے MVP موازنے وچ گندم، چنا تے سرسوں شامل نیں۔","rotation_kharif_scope":"خریف دے MVP موازنے وچ چاول، مکئی تے مونگ شامل نیں۔","rotation_scope_only":"دائرے وچ شمولیت صرف ایپ دی حد اے؛ ہور فصل دی زرعی ناموزونیت دا فیصلہ نئیں۔",
"rotation_previous_crop":"پچھلی فصل","rotation_other_crop":"ہور (کسان دی وضاحت)","rotation_previous_unknown":"پچھلی فصل نامعلوم","rotation_intended_crop":"اگلی ارادہ شدہ فصل","rotation_not_decided":"ہنیں فیصلہ نئیں","rotation_season":"اگلا موسم","rotation_irrigation":"آبپاشی دی دستیابی","rotation_soil":"مٹی دی بناوٹ","rotation_ph":"نپیا ہویا مٹی دا pH","rotation_acreage":"فارم دا رقبہ (ایکڑ)","rotation_budget":"پورے موسم دا بجٹ (روپے)","rotation_budget_per_acre":"فی ایکڑ دستیاب بجٹ (فصل دی لاگت نئیں)",
"rotation_mode":"موازنے دا طریقہ","rotation_evidence_mode":"ثبوت پہلے (طے شدہ)","rotation_scenario_mode":"فرضی منظرنامے کا موازنہ","rotation_evidence_default":"ثبوت پہلے طے شدہ اے۔ دستاویزی معلومات صرف وضاحتی نیں؛ موجودہ کیٹلاگ عددی موزونیت درجہ بندی دی اجازت نئیں دیندا۔","rotation_compare":"فصل دا موازنہ کرو","rotation_rerun":"موازنہ فیر کرو","rotation_result_stale":"فارم یا موازنے دی معلومات بدلی اے، اس لئی پچھلا نتیجہ پرانا اے۔ تازہ نتیجے لئی موازنہ فیر کرو۔",
"rotation_baseline":"ارادہ شدہ بنیادی فصل","rotation_alternative":"متبادل","rotation_transition":"فصل دی تبدیلی","rotation_out_of_scope":"تہاڈی ارادہ شدہ فصل موجودہ موسمی MVP دائرے توں باہر اے۔ اوہدی جگہ کوئی ہور فصل نئیں لائی؛ اختلاف حل ہون تک درجہ بندی روک دتی گئی اے۔","rotation_not_decided_note":"ارادہ شدہ فصل نئیں چنی گئی؛ کوئی بنیادی فصل فرض نئیں کیتی گئی۔","rotation_unknown_previous_note":"پچھلی فصل نامعلوم یا ہور درج اے؛ فصل دی پچھلی تاریخ دا جائزہ حل نئیں ہویا۔",
"rotation_status_evidence":"ثبوت پہلے موازنہ موجود اے؛ موجودہ کیٹلاگ عددی فصل موزونیت درجہ بندی دی اجازت نئیں دیندا۔","rotation_status_unavailable":"درجہ بندی دستیاب نئیں","rotation_status_scenario":"مشروط فرضی موازنہ","rotation_status_leader":"انہاں مفروضیاں تحت منظرنامے دا سرِفہرست نتیجہ","rotation_status_no_leader":"کوئی واضح منظرنامہ رہنما نئیں","rotation_status_sensitive":"نتیجہ آزمائے گئے مفروضیاں نال بدل سکدا اے","rotation_abstention":"درجہ بندی روکنے دی وجہ","rotation_next_steps":"اگلے فائدہ مند قدم","rotation_next_soil":"مٹی دی معلومات درکار ہووے تے نپیا ہویا ٹیسٹ کراؤ۔","rotation_next_water":"مقامی آبپاشی دی تصدیق کرو؛ ایہہ موازنہ پانی دی مقدار نئیں کڈھدا۔","rotation_next_adviser":"کھیت مطابق مشورے لئی مقامی زرعی توسیعی افسر نال گل کرو۔","rotation_next_economics":"فصل دے اخراجات، آمدن تے منافع لئی فارم معاشیات صفحہ کھولو۔",
"rotation_factor_climate":"موسمی سامنا","rotation_factor_water":"پانی","rotation_factor_soil":"مٹی","rotation_factor_profitability":"منافع","rotation_factor_rotation":"فصل دا ردوبدل","rotation_factors":"عوامل دا موازنہ","rotation_score":"فرضی اسکور (0–100)","rotation_scenario_index":"مشروط منظرنامہ انڈیکس","rotation_weight":"اصل وزن","rotation_contribution":"وزنی حصہ","rotation_comparable_factors":"سانجھا عامل مجموعہ","rotation_evaluated_coverage":"استعمال شدہ وزن دی کوریج","rotation_sourced_coverage":"ماخذی حساب دی کوریج","rotation_hypothetical_coverage":"فرضی کوریج","rotation_not_sourced":"ماخذی عددی حساب دی اجازت نئیں۔","rotation_profit_unavailable":"ایہہ حساب فارم معاشیات صفحے اُتے دستیاب اے۔","rotation_score_unavailable":"دستیاب نئیں — صفر نئیں منیا","rotation_descriptive_only":"صرف وضاحتی ثبوت؛ عددی اسکور دی اجازت نئیں۔","rotation_no_common":"فصلیں منصفانہ موازنے لئی کافی سانجھے عامل نئیں رکھدیاں۔","rotation_essential_missing":"اک ضروری فرضی عامل دستیاب نئیں۔","rotation_coverage_low":"سانجھے استعمال شدہ وزن دی کوریج نمونے دی 60٪ حد توں گھٹ اے۔","rotation_climate_required":"موسمی موازنے لئی ایتھے میل کھان والا تاریخی ڈیٹا ضروری اے۔",
"rotation_climate_context":"تاریخی موسم دا تناظر","rotation_climate_missing":"ایس مقام لئی میل کھان والا آف لائن تاریخی ڈیٹا نئیں۔ ضلع دا ڈیٹا چپکے نال نئیں ورتیا گیا۔","rotation_use_district":"ضلع دے حوالہ مقام نوں واضح طور تے چن کے وریو","rotation_district_limitation":"ایہہ ضلع دے شائع شدہ حوالہ نقطے دا ڈیٹا اے، تہاڈے کھیت دے ٹھیک نقاط دا نئیں۔ محفوظ کھیت دا مقام نئیں بدلیا۔","rotation_climate_dataset":"ڈیٹا مجموعہ","rotation_climate_location":"چنیا مقام","rotation_location_type":"مقام دی قسم","rotation_climate_period":"تاریخی عرصہ","rotation_retrieved":"وصولی","rotation_source":"ڈیٹا ماخذ","rotation_historical_coverage":"تمام ضروری متغیراں دی کوریج","rotation_reporting_window":"وضاحتی رپورٹنگ عرصہ","rotation_complete_periods":"پوریاں مدتّاں","rotation_historical_rain":"پورے عرصے دی اوسط بارش (ملی میٹر)","rotation_historical_temp":"پورے عرصے دا اوسط درجہ حرارت (°C)","rotation_reporting_limit":"صرف نمونے دا رپورٹنگ عرصہ؛ عمومی فصل کیلنڈر یا موزونیت حد نئیں۔",
"rotation_demo_enable":"فرضی مظاہرے دے مفروضے چالو کرو","rotation_demo_title":"فرضی ترجیحی مظاہرہ","rotation_demo_notice":"ایہہ فرضی قدراں صرف حساب سمجھاؤن لئی نیں۔ ایہہ ماخذی حقیقت، فصل دی کارکردگی دی پیمائش یا پنجاب لئی تصدیق شدہ موزونیت نئیں۔","rotation_ack":"میں سمجھدا/دی آں کہ ایہہ اسکور فرضی ترجیح نیں، فصل دی موزونیت دا ثبوت یا کاشت دی سفارش نئیں۔","rotation_assumptions":"منظرنامے دے مفروضے ویکھو تے بدلو","rotation_use_score":"ایہہ فرضی قدر استعمال کرو","rotation_assumption_provenance":"ماخذ: فرضی مظاہرہ / کسان بدَل سکدا اے","rotation_scenario_values":"منظرنامے دیاں قدراں","rotation_scenario_required":"عددی نتیجے توں پہلاں مظاہرے دے مفروضے چالو کرو تے فرضی نوعیت دی تصدیق کرو۔","rotation_results_hypothetical":"فرضی موازنہ — تصدیق شدہ زرعی سفارش نئیں۔","rotation_sensitivity":"حساسیت دی جانچ","rotation_sensitivity_policy":"{count} قدراں وچ اک اک کرکے ±{points} پوائنٹ تبدیلی آزمائی۔ ایہہ سارے غیر یقینی امکان نئیں جانچدی۔","rotation_sensitivity_changed":"چھوٹی مفروضاتی تبدیلی نال سرِفہرست فصل بدلی یا غیر واضح ہوئی۔ شروع دی ترتیب مضبوط نئیں۔","rotation_sensitivity_stable":"آزمائے گئے اک وقتی بدلاؤ وچ سرِفہرست نئیں بدلی؛ ایہہ سائنسی اعتماد نئیں۔","rotation_near_tie":"سرِفہرست فرضی قدراں نمونے دی {points} پوائنٹ قریب برابر حد اندر نیں۔","rotation_tie":"مفروضیاں تحت فصلیں برابر نیں؛ شناختی ترتیب صرف مستقل نمائش لئی اے۔",
"rotation_source_facts":"دستاویزی زرعی معلومات","rotation_family":"دستاویزی فصل خاندان","rotation_no_pair_rule":"فصل دی جوڑی لئی تصدیق شدہ پابندی موجود نئیں۔","rotation_pair_context":"دستاویزی فصل ردوبدل تناظر (ماپیا فائدہ نئیں)","rotation_mvp_included":"موسمی MVP دائرے وچ شامل","rotation_mvp_excluded":"موجودہ MVP ایپ دائرے توں باہر","rotation_no_suitability":"فصل دی موزونیت دا کوئی نتیجہ نئیں کڈیا گیا۔","rotation_export":"محدود معلومات والا نتیجہ ڈاؤن لوڈ کریں","rotation_export_note":"محدود معلومات والی فائل گمنام نہیں ہے۔ عددی نتائج حساس ہو سکتے ہیں؛ عوامی تحقیق کے لیے فرضی فارم استعمال کریں۔","rotation_error":"مقامی دستیاب ڈیٹا نال موازنہ مکمل نئیں ہویا۔ معلومات ویکھ کے فیر کوشش کرو۔","rotation_stale":"موازنہ تازہ کرو","rotation_decision_support":"فیصلہ سازی دا نمونہ؛ مقامی زرعی مشورے دا بدل نئیں۔","rotation_missing_pH":"درج نئیں","rotation_irrigation_rainfed":"بارش اُتے منحصر","rotation_irrigation_limited":"محدود","rotation_irrigation_reliable":"قابل اعتماد","rotation_irrigation_unknown":"نامعلوم","rotation_soil_sandy":"ریتلی","rotation_soil_loamy":"میرا","rotation_soil_clayey":"چکنی","rotation_soil_unknown":"نامعلوم"
}
_ROTATION_PA = {
"rotation_plan_title":"اگلی فصل دا منصوبہ","rotation_plan_intro":"دستاویزی فصل دی معلومات تے تاریخی موسم دا موازنہ کرو۔ ایہہ فیصلہ سازی دا نمونہ فصل دی موزونیت ثابت نئیں کردا۔",
"rotation_need_farm":"محفوظ فارم دی معلومات لئی فعال فارم چنو۔ تہاڈے ناں تے کوئی فرضی کسان نئیں بنایا جاندا۔","rotation_open_farm":"فارم پروفائل کھولو","rotation_farm_summary":"فعال فارم دی معلومات","rotation_no_active":"کوئی فعال فارم نئیں چنیا۔ فصل دی معلومات والی لائبریری تھلے موجود اے۔",
"rotation_crop_library":"فصل دی زرعی معلومات","rotation_candidate_scope":"موجودہ ایپ دا دائرہ","rotation_candidates":"موازنے دیاں فصلیں","rotation_rabi_scope":"ربیع دے MVP موازنے وچ کنک، چھولے تے سرہوں شامل نیں۔","rotation_kharif_scope":"خریف دے MVP موازنے وچ جھونا، مکئی تے مونگ شامل نیں۔","rotation_scope_only":"ایپ دے دائرے وچ شامل ہونا صرف ایپ دی حد اے، ہور فصل دی زرعی ناموزونیت نئیں۔",
"rotation_previous_crop":"پچھلی فصل","rotation_other_crop":"ہور (کسان دی وضاحت)","rotation_previous_unknown":"پچھلی فصل نامعلوم","rotation_intended_crop":"اگلی ارادہ شدہ فصل","rotation_not_decided":"ہنیں فیصلہ نئیں","rotation_season":"اگلا موسم","rotation_irrigation":"آبپاشی دی دستیابی","rotation_soil":"مٹی دی بناوٹ","rotation_ph":"نپیا ہویا مٹی دا pH","rotation_acreage":"فارم دا رقبہ (ایکڑ)","rotation_budget":"پورے موسم دا بجٹ (روپے)","rotation_budget_per_acre":"فی ایکڑ دستیاب بجٹ (فصل دی لاگت نئیں)",
"rotation_mode":"موازنے دا طریقہ","rotation_evidence_mode":"ثبوت پہلے (طے شدہ)","rotation_scenario_mode":"فرضی منظرنامے دا موازنہ","rotation_evidence_default":"ثبوت پہلے طے اے۔ دستاویزی معلومات وضاحتی نیں؛ کیٹلاگ عددی موزونیت درجہ بندی دی اجازت نئیں دیندا۔","rotation_compare":"فصل دا موازنہ کرو","rotation_rerun":"موازنہ ول کرو","rotation_result_stale":"فارم یا موازنے دی معلومات بدلی اے، پچھلا نتیجہ پرانا اے۔ تازہ نتیجے لئی موازنہ ول کرو۔",
"rotation_baseline":"ارادہ شدہ بنیادی فصل","rotation_alternative":"متبادل","rotation_transition":"فصل دی تبدیلی","rotation_out_of_scope":"ارادہ شدہ فصل موسمی MVP دائرے توں باہر اے۔ اوہدی جگہ ہور فصل نئیں لائی؛ اختلاف حل ہون تک درجہ بندی روک دتی اے۔","rotation_not_decided_note":"ارادہ شدہ فصل نئیں چنی؛ کوئی بنیادی فصل فرض نئیں کیتی۔","rotation_unknown_previous_note":"پچھلی فصل نامعلوم یا ہور اے؛ پچھلی فصل دی بنیاد اُتے جائزہ حل نئیں ہویا۔",
"rotation_status_evidence":"ثبوت پہلے موازنہ موجود اے؛ کیٹلاگ عددی فصل موزونیت درجہ بندی دی اجازت نئیں دیندا۔","rotation_status_unavailable":"درجہ بندی دستیاب نئیں","rotation_status_scenario":"مشروط فرضی موازنہ","rotation_status_leader":"ایناں مفروضیاں تھلے منظرنامے دا رہنما","rotation_status_no_leader":"کوئی واضح منظرنامہ رہنما نئیں","rotation_status_sensitive":"نتیجہ آزمائے مفروضیاں نال بدل سکدا اے","rotation_abstention":"درجہ بندی روکنے دی وجہ","rotation_next_steps":"اگلے فائدہ مند کم","rotation_next_soil":"مٹی دی معلومات چاہیدی ہووے تے نپیا ہویا ٹیسٹ کراؤ۔","rotation_next_water":"مقامی آبپاشی دی تصدیق کرو؛ ایہہ موازنہ پانی دی مقدار نئیں کڈھدا۔","rotation_next_adviser":"کھیت مخصوص مشورے لئی مقامی زرعی توسیعی افسر نال گل کرو۔","rotation_next_economics":"فصل دے اخراجات، آمدن تے منافع لئی فارم معاشیات صفحہ کھولو۔",
"rotation_factor_climate":"موسمی سامنا","rotation_factor_water":"پانی","rotation_factor_soil":"مٹی","rotation_factor_profitability":"منافع","rotation_factor_rotation":"فصل دا ردوبدل","rotation_factors":"عوامل دا موازنہ","rotation_score":"فرضی اسکور (0–100)","rotation_scenario_index":"مشروط منظرنامہ انڈیکس","rotation_weight":"اصل وزن","rotation_contribution":"وزنی حصہ","rotation_comparable_factors":"سانجھا عامل مجموعہ","rotation_evaluated_coverage":"استعمال شدہ وزن دی کوریج","rotation_sourced_coverage":"ماخذی حساب دی کوریج","rotation_hypothetical_coverage":"فرضی کوریج","rotation_not_sourced":"ماخذی عددی حساب دی اجازت نئیں۔","rotation_profit_unavailable":"ایہہ حساب فارم معاشیات صفحے اُتے دستیاب اے۔","rotation_score_unavailable":"دستیاب نئیں — صفر نئیں منیا","rotation_descriptive_only":"صرف وضاحتی ثبوت؛ عددی اسکور دی اجازت نئیں۔","rotation_no_common":"فصلیں منصفانہ موازنے لئی کافی سانجھے عامل نئیں رکھدیاں۔","rotation_essential_missing":"اک ضروری فرضی عامل دستیاب نئیں۔","rotation_coverage_low":"سانجھے استعمال شدہ وزن دی کوریج 60٪ نمونہ حد توں گھٹ اے۔","rotation_climate_required":"موسمی موازنے لئی ایتھے میل کھان والا تاریخی ڈیٹا ضروری اے۔",
"rotation_climate_context":"تاریخی موسم دا تناظر","rotation_climate_missing":"ایس مقام لئی میل کھان والا آف لائن ڈیٹا نئیں۔ ضلع دا ڈیٹا چپکے نال نئیں ورتیا۔","rotation_use_district":"ضلع دے حوالہ مقام نوں واضح طور تے چنو","rotation_district_limitation":"ایہہ ضلع دے شائع حوالہ نقطے دا ڈیٹا اے، تہاڈے کھیت دے ٹھیک مقام دا نئیں۔ محفوظ فارم دا مقام نئیں بدلیا۔","rotation_climate_dataset":"ڈیٹا مجموعہ","rotation_climate_location":"چنیا مقام","rotation_location_type":"مقام دی قسم","rotation_climate_period":"تاریخی عرصہ","rotation_retrieved":"وصولی","rotation_source":"ڈیٹا ماخذ","rotation_historical_coverage":"تمام ضروری متغیراں دی کوریج","rotation_reporting_window":"وضاحتی رپورٹنگ عرصہ","rotation_complete_periods":"پوریاں مدتّاں","rotation_historical_rain":"پورے عرصے دی اوسط بارش (ملی میٹر)","rotation_historical_temp":"پورے عرصے دا اوسط درجہ حرارت (°C)","rotation_reporting_limit":"نمونے دا رپورٹنگ عرصہ اے، عمومی فصل کیلنڈر یا موزونیت حد نئیں۔",
"rotation_demo_enable":"فرضی مظاہرے دے مفروضے چالو کرو","rotation_demo_title":"فرضی ترجیحی مظاہرہ","rotation_demo_notice":"ایہہ فرضی قدراں صرف حساب وکھاؤن لئی نیں۔ ایہہ ماخذی حقیقت، فصل دی کارکردگی یا پنجاب لئی تصدیق شدہ موزونیت نئیں۔","rotation_ack":"میں سمجھدا/دی آں ایہہ اسکور فرضی ترجیح نیں، موزونیت دا ثبوت یا کاشت دی سفارش نئیں۔","rotation_assumptions":"منظرنامے دے مفروضے ویکھو تے بدلو","rotation_use_score":"ایہہ فرضی قدر ورتو","rotation_assumption_provenance":"ماخذ: فرضی مظاہرہ / کسان بدل سکدا اے","rotation_scenario_values":"منظرنامے دیاں قدراں","rotation_scenario_required":"عددی نتیجے توں پہلاں فرضی مفروضے چالو کرو تے انہاں دی تصدیق کرو۔","rotation_results_hypothetical":"فرضی موازنہ — تصدیق شدہ زرعی سفارش نئیں۔","rotation_sensitivity":"حساسیت دی جانچ","rotation_sensitivity_policy":"{count} قدراں وچ اک اک کرکے ±{points} پوائنٹ تبدیلی آزمائی۔ ایہہ ساری غیر یقینی جانچ نئیں۔","rotation_sensitivity_changed":"چھوٹی مفروضاتی تبدیلی نال رہنما فصل بدلی یا غیر واضح ہوئی؛ شروع دی ترتیب مضبوط نئیں۔","rotation_sensitivity_stable":"آزمائے گئے اک وقتی بدلاؤ وچ رہنما نئیں بدلیا؛ ایہہ سائنسی اعتماد نئیں۔","rotation_near_tie":"سرِفہرست فرضی قدراں {points} پوائنٹ قریب برابر حد اندر نیں۔","rotation_tie":"مفروضیاں تحت فصلیں برابر نیں؛ شناختی ترتیب صرف نمائش لئی اے۔",
"rotation_source_facts":"دستاویزی زرعی معلومات","rotation_family":"دستاویزی فصل خاندان","rotation_no_pair_rule":"فصل دی جوڑی لئی تصدیق شدہ پابندی موجود نئیں۔","rotation_pair_context":"دستاویزی فصل ردوبدل دا تناظر (ماپیا فائدہ نئیں)","rotation_mvp_included":"موسمی MVP دائرے وچ شامل","rotation_mvp_excluded":"موجودہ MVP ایپ دائرے توں باہر","rotation_no_suitability":"فصل دی موزونیت دا کوئی نتیجہ نئیں۔","rotation_export":"گھٹ معلومات والا نتیجہ ڈاؤن لوڈ کرو","rotation_export_note":"گھٹ معلومات والی فائل گمنام نئیں۔ عددی نتیجے حساس ہو سکدے نیں؛ عوامی تحقیق لئی فرضی فارم ورتو۔","rotation_error":"مقامی ڈیٹا نال موازنہ مکمل نئیں ہویا۔ معلومات ویکھ کے فیر کوشش کرو۔","rotation_stale":"موازنہ تازہ کرو","rotation_decision_support":"فیصلہ سازی دا نمونہ اے؛ مقامی زرعی مشورے دا بدل نئیں۔","rotation_missing_pH":"درج نئیں","rotation_irrigation_rainfed":"مینہ اُتے منحصر","rotation_irrigation_limited":"محدود","rotation_irrigation_reliable":"قابلِ بھروسا","rotation_irrigation_unknown":"نامعلوم","rotation_soil_sandy":"ریتلی","rotation_soil_loamy":"میری","rotation_soil_clayey":"چکنی","rotation_soil_unknown":"نامعلوم"
}
TRANSLATIONS["English"].update(_ROTATION_EN)
TRANSLATIONS["اردو"].update(_ROTATION_UR)
TRANSLATIONS["پنجابی"].update(_ROTATION_PA)
TRANSLATIONS["English"].update({"rotation_factor":"Factor","rotation_unknown_irrigation":"Irrigation is recorded as unknown; no water availability or volume is inferred.","rotation_unknown_soil":"Soil texture is unknown; no soil compatibility is inferred.","rotation_family":"Documented crop family","rotation_climate_limit":"Point-based gridded exposure does not establish field conditions or crop suitability."})
TRANSLATIONS["اردو"].update({"rotation_factor":"عامل","rotation_unknown_irrigation":"آبپاشی نامعلوم درج ہے؛ پانی کی دستیابی یا مقدار فرض نہیں کی گئی۔","rotation_unknown_soil":"مٹی کی بناوٹ نامعلوم ہے؛ مٹی کی موافقت فرض نہیں کی گئی۔","rotation_family":"دستاویزی فصل خاندان","rotation_climate_limit":"نقطہ جاتی گرڈ ڈیٹا کھیت کے حالات یا فصل کی موزونیت ثابت نہیں کرتا۔"})
TRANSLATIONS["پنجابی"].update({"rotation_factor":"عامل","rotation_unknown_irrigation":"آبپاشی نامعلوم درج اے؛ پانی دی دستیابی یا مقدار فرض نئیں کیتی۔","rotation_unknown_soil":"مٹی دی بناوٹ نامعلوم اے؛ مٹی دی موافقت فرض نئیں کیتی۔","rotation_family":"دستاویزی فصل خاندان","rotation_climate_limit":"نقطہ وار گرڈ ڈیٹا کھیت دے حالات یا فصل دی موزونیت ثابت نئیں کردا۔"})

# Evidence-first comparison: original source limitations are explicitly labelled.
TRANSLATIONS["English"].update({"rotation_original_scope": "Original source scope and limitations (English)", "rotation_next_variety": "Confirm the intended crop, variety and current local planting window.", "rotation_next_climate": "Obtain matching historical climate information before relying on climate-informed comparisons."})
TRANSLATIONS["اردو"].update({"rotation_original_scope": "اصل ماخذ کا دائرہ اور حدود (انگریزی)", "rotation_next_variety": "ارادہ شدہ فصل، قسم اور مقامی کاشت کے موجودہ وقت کی تصدیق کریں۔", "rotation_next_climate": "موسمی موازنے پر انحصار کرنے سے پہلے متعلقہ تاریخی موسمی معلومات حاصل کریں۔"})
TRANSLATIONS["پنجابی"].update({"rotation_original_scope": "اصل ماخذ دا دائرہ تے حدواں (انگریزی)", "rotation_next_variety": "ارادے والی فصل، قسم تے مقامی کاشت دے موجودہ ویلے دی تصدیق کرو۔", "rotation_next_climate": "موسمی موازنے تے بھروسا کرن توں پہلاں میل کھاندی تاریخی موسم دی معلومات لو۔"})


# M05 localized decision messages; source identifiers remain technical details.
TRANSLATIONS['English'].update({
    'rotation_reason_climate_insufficient': 'Historical observations do not meet the required joint coverage or complete-period policy. No climate-informed ranking is available.',
    'rotation_reason_climate_window': 'The historical reporting window does not match the upcoming season. Select matching climate information.',
    'rotation_reason_climate_identity': 'The historical dataset could not be validated. No climate-informed ranking is available.',
    'rotation_reason_climate_location': 'The climate location does not match the farm or an explicitly selected district reference.',
    'rotation_reason_scope': 'No supported candidates are available for this season.',
    'rotation_reason_provenance': 'Some assumptions use incompatible provenance categories; those factors are excluded from comparison.',
    'rotation_location_district_reference': 'District reference point',
    'rotation_location_custom_farm_coordinates': 'Custom farm coordinates',
    'rotation_provenance_synthetic_demo': 'Synthetic demonstration assumption',
    'rotation_provenance_user_supplied': 'User-supplied assumption',
    'rotation_provenance_explicitly_configured_policy': 'Explicitly configured policy assumption',
    'rotation_provenance_sourced_descriptive': 'Source-backed descriptive evidence',
    'rotation_provenance_sourced_computation': 'Source-backed calculation',
    'rotation_provenance_unavailable': 'Unavailable',
    'rotation_original_detail': 'Original source detail (English)',
    'rotation_coverage_low': 'Shared evaluated weight coverage is below the configured minimum.',
    'rotation_family_poaceae': 'Grass family (Poaceae)',
    'rotation_family_fabaceae': 'Legume family (Fabaceae)',
    'rotation_family_brassicaceae': 'Mustard family (Brassicaceae)',
    'rotation_soil_maize_detail': 'Good internal drainage is preferred. The manual gives an optimum pH preference of 6–7 and says growth is possible at 6.5–8. These are not hard exclusions.',
    'rotation_soil_mung_detail': 'Well-drained loam to sandy loam is preferred. The manual describes waterlogging and high salinity or alkalinity as adverse; no numerical exclusion threshold is established.',
})
TRANSLATIONS['اردو'].update({
    'rotation_reason_climate_insufficient': 'تاریخی مشاہدات مشترکہ ڈیٹا کوریج یا مکمل ادوار کی مطلوبہ حد پوری نہیں کرتے۔ موسمی بنیاد پر درجہ بندی دستیاب نہیں۔',
    'rotation_reason_climate_window': 'تاریخی رپورٹنگ کا عرصہ آنے والے موسم سے مطابقت نہیں رکھتا۔ متعلقہ موسمی معلومات منتخب کریں۔',
    'rotation_reason_climate_identity': 'تاریخی ڈیٹا کی تصدیق نہیں ہو سکی۔ موسمی بنیاد پر درجہ بندی دستیاب نہیں۔',
    'rotation_reason_climate_location': 'موسمی مقام فارم یا واضح طور پر منتخب ضلعی حوالہ مقام سے مطابقت نہیں رکھتا۔',
    'rotation_reason_scope': 'اس موسم کے لیے موجودہ دائرے میں کوئی فصل دستیاب نہیں۔',
    'rotation_reason_provenance': 'کچھ مفروضوں کی ماخذی اقسام مختلف ہیں؛ ان عوامل کو موازنے سے خارج کیا گیا ہے۔',
    'rotation_location_district_reference': 'ضلع کا حوالہ مقام',
    'rotation_location_custom_farm_coordinates': 'فارم کے درج کردہ نقاط',
    'rotation_provenance_synthetic_demo': 'فرضی مظاہرے کا مفروضہ',
    'rotation_provenance_user_supplied': 'صارف کا درج کردہ مفروضہ',
    'rotation_provenance_explicitly_configured_policy': 'واضح طور پر مقرر کردہ پالیسی کا مفروضہ',
    'rotation_provenance_sourced_descriptive': 'ماخذ پر مبنی وضاحتی ثبوت',
    'rotation_provenance_sourced_computation': 'ماخذ پر مبنی حساب',
    'rotation_provenance_unavailable': 'دستیاب نہیں',
    'rotation_original_detail': 'اصل ماخذ کی تفصیل (انگریزی)',
    'rotation_coverage_low': 'مشترکہ استعمال شدہ وزن کی کوریج مقررہ کم از کم حد سے کم ہے۔',
    'rotation_family_poaceae': 'گھاس کا خاندان (Poaceae)',
    'rotation_family_fabaceae': 'دالوں کا خاندان (Fabaceae)',
    'rotation_family_brassicaceae': 'سرسوں کا خاندان (Brassicaceae)',
    'rotation_soil_maize_detail': 'اچھی اندرونی نکاسی ترجیح ہے۔ دستی کتاب میں ترجیحی pH 6–7 ہے اور 6.5–8 پر بھی بڑھنے کا ذکر ہے۔ یہ قطعی ممانعت نہیں۔',
    'rotation_soil_mung_detail': 'اچھی نکاسی والی میرا سے ریتلی میرا مٹی ترجیح ہے۔ دستی کتاب میں پانی کھڑا رہنے اور زیادہ شوریت یا کھار کو نقصان دہ بتایا گیا ہے؛ کوئی عددی ممانعت مقرر نہیں۔',
})
TRANSLATIONS['پنجابی'].update({
    'rotation_reason_climate_insufficient': 'تاریخی مشاہدے سانجھی ڈیٹا کوریج یا پوریاں مدتّاں دی لوڑ پوری نئیں کردے۔ موسم دی بنیاد تے درجہ بندی دستیاب نئیں۔',
    'rotation_reason_climate_window': 'تاریخی رپورٹنگ دا عرصہ اگلے موسم نال میل نئیں کھاندا۔ میل کھاندی موسمی معلومات چنو۔',
    'rotation_reason_climate_identity': 'تاریخی ڈیٹا دی تصدیق نئیں ہو سکی۔ موسم دی بنیاد تے درجہ بندی دستیاب نئیں۔',
    'rotation_reason_climate_location': 'موسمی مقام فارم یا واضح طور تے چنے ضلع دے حوالہ مقام نال میل نئیں کھاندا۔',
    'rotation_reason_scope': 'ایس موسم لئی موجودہ دائرے وچ کوئی فصل دستیاب نئیں۔',
    'rotation_reason_provenance': 'کجھ مفروضیاں دیاں ماخذی قسماں وکھ نیں؛ اوہ عامل موازنے توں باہر نیں۔',
    'rotation_location_district_reference': 'ضلع دا حوالہ مقام',
    'rotation_location_custom_farm_coordinates': 'فارم دے درج کیتے نقاط',
    'rotation_provenance_synthetic_demo': 'فرضی مظاہرے دا مفروضہ',
    'rotation_provenance_user_supplied': 'صارف دا درج کیتا مفروضہ',
    'rotation_provenance_explicitly_configured_policy': 'واضح مقرر کیتی پالیسی دا مفروضہ',
    'rotation_provenance_sourced_descriptive': 'ماخذ تے مبنی وضاحتی ثبوت',
    'rotation_provenance_sourced_computation': 'ماخذ تے مبنی حساب',
    'rotation_provenance_unavailable': 'دستیاب نئیں',
    'rotation_original_detail': 'اصل ماخذ دی تفصیل (انگریزی)',
    'rotation_coverage_low': 'سانجھے استعمال شدہ وزن دی کوریج مقرر گھٹ توں گھٹ حد توں تھلے اے۔',
    'rotation_family_poaceae': 'گھاہ دا خاندان (Poaceae)',
    'rotation_family_fabaceae': 'دالاں دا خاندان (Fabaceae)',
    'rotation_family_brassicaceae': 'سرہوں دا خاندان (Brassicaceae)',
    'rotation_soil_maize_detail': 'چنگی اندرونی نکاسی ترجیح اے۔ دستی کتاب وچ ترجیحی pH 6–7 اے تے 6.5–8 تے وی اگن دا ذکر اے۔ ایہہ قطعی پابندی نئیں۔',
    'rotation_soil_mung_detail': 'چنگی نکاسی والی میری توں ریتلی میری مٹی ترجیح اے۔ دستی کتاب وچ کھڑا پانی تے ودھ شور یا کھار نوں نقصان دہ دسیا اے؛ کوئی عددی پابندی مقرر نئیں۔',
})

# Keep the overview's scope labels aligned with the working application.
TRANSLATIONS["English"].update({
    "planned": "Current prototype scope",
    "capabilities": "Available tools",
    "cap_intro": "Farm, climate, rotation, economics, assistant, dashboard and report tools in one local workspace.",
})
TRANSLATIONS["اردو"].update({
    "planned": "موجودہ نمونے کا دائرہ",
    "capabilities": "دستیاب اوزار",
    "cap_intro": "فارم، موسم، فصل گردش، معاشیات، معاون، ڈیش بورڈ اور رپورٹ کے اوزار ایک مقامی جگہ پر۔",
})
TRANSLATIONS["پنجابی"].update({
    "planned": "موجودہ نمونے دا دائرہ",
    "capabilities": "دستیاب اوزار",
    "cap_intro": "کھیت، موسم، فصل دی واری، معاشیات، مددگار، ڈیش بورڈ تے رپورٹ دے اوزار اک مقامی تھاں تے۔",
})

# Complete localization for the evidence PDF. Keep these in the same catalog as
# the application UI so PDF labels cannot drift into a separate translation set.
_REPORT_LABELS = {
    "English": {
        "report_district":"District", "report_acreage":"Farm acreage", "report_previous_crop":"Previous crop",
        "report_next_season":"Next season", "report_irrigation":"Irrigation", "report_soil":"Soil texture",
        "report_budget":"Seasonal budget", "report_crop":"Crop", "report_catalog":"Catalog identity",
        "report_supported_seasons":"Supported seasons", "report_dataset":"Dataset", "report_location":"Location reference",
        "report_period":"Reporting period", "report_precipitation":"Historical precipitation mean (mm)",
        "report_temperature":"Historical temperature mean (°C)", "report_forecast":"Forecast values",
        "report_analysis_mode":"Analysis mode", "report_ranking_status":"Ranking status",
        "report_conditional_leader":"Conditional leader", "report_candidate_order":"M05 candidate order",
        "report_blockers":"Blocking reasons", "report_calculation_class":"Calculation classification",
        "report_cultivated_acreage":"Cultivated acreage", "report_base_profit":"Base net profit",
        "report_scenario_coverage":"Scenario coverage", "report_evaluated_of":"evaluated of",
        "report_complete":"complete", "report_sensitivity":"Sensitivity adjustment",
        "report_comparison":"M06 comparison", "report_comparable":"comparable", "report_leader":"leader",
        "report_ties":"ties", "report_provenance":"Provenance", "report_module":"Module",
        "report_classification":"Classification", "report_source_ids":"Source IDs", "report_dataset_id":"Dataset ID",
        "report_coverage":"Coverage", "report_expected":"Expected", "report_observed":"Observed",
        "report_forecast_date":"Forecast date", "report_precipitation_mm":"Precipitation (mm)",
        "report_temperature_c":"Temperature (°C)", "report_minimum":"Minimum", "report_maximum":"Maximum",
        "report_status":"Status", "report_value":"Value", "report_unavailable":"Unavailable",
        "report_yes":"Yes", "report_no":"No", "report_acres":"acres", "report_pkr":"PKR",
    },
    "اردو": {
        "report_district":"ضلع", "report_acreage":"فارم کا رقبہ", "report_previous_crop":"پچھلی فصل",
        "report_next_season":"اگلا موسم", "report_irrigation":"آبپاشی", "report_soil":"مٹی کی ساخت",
        "report_budget":"موسمی بجٹ", "report_crop":"فصل", "report_catalog":"کیٹلاگ کی شناخت",
        "report_supported_seasons":"دستیاب موسم", "report_dataset":"ڈیٹا سیٹ", "report_location":"مقام کا حوالہ",
        "report_period":"رپورٹنگ کی مدت", "report_precipitation":"تاریخی اوسط بارش (ملی میٹر)",
        "report_temperature":"تاریخی اوسط درجہ حرارت (°C)", "report_forecast":"پیش گوئی کی قدریں",
        "report_analysis_mode":"تجزیے کا طریقہ", "report_ranking_status":"درجہ بندی کی حالت",
        "report_conditional_leader":"مشروط برتری", "report_candidate_order":"M05 امیدوار فصلوں کی ترتیب",
        "report_blockers":"رکاوٹ کی وجوہ", "report_calculation_class":"حساب کی درجہ بندی",
        "report_cultivated_acreage":"کاشت شدہ رقبہ", "report_base_profit":"بنیادی خالص منافع",
        "report_scenario_coverage":"منظرناموں کی کوریج", "report_evaluated_of":"میں سے جانچے گئے",
        "report_complete":"مکمل", "report_sensitivity":"حساسیت کی تبدیلی",
        "report_comparison":"M06 موازنہ", "report_comparable":"قابلِ موازنہ", "report_leader":"برتر فصل",
        "report_ties":"برابر فصلیں", "report_provenance":"ماخذی تفصیل", "report_module":"ماڈیول",
        "report_classification":"درجہ بندی", "report_source_ids":"ماخذ کی شناختیں", "report_dataset_id":"ڈیٹا سیٹ کی شناخت",
        "report_coverage":"کوریج", "report_expected":"متوقع", "report_observed":"مشاہدہ شدہ",
        "report_forecast_date":"پیش گوئی کی تاریخ", "report_precipitation_mm":"بارش (ملی میٹر)",
        "report_temperature_c":"درجہ حرارت (°C)", "report_minimum":"کم سے کم", "report_maximum":"زیادہ سے زیادہ",
        "report_status":"حالت", "report_value":"قدر", "report_unavailable":"دستیاب نہیں",
        "report_yes":"ہاں", "report_no":"نہیں", "report_acres":"ایکڑ", "report_pkr":"پاکستانی روپے",
    },
    "پنجابی": {
        "report_district":"ضلع", "report_acreage":"کھیت دا رقبہ", "report_previous_crop":"پچھلی فصل",
        "report_next_season":"اگلا موسم", "report_irrigation":"آبپاشی", "report_soil":"مٹی دی بناوٹ",
        "report_budget":"موسمی بجٹ", "report_crop":"فصل", "report_catalog":"کیٹلاگ دی شناخت",
        "report_supported_seasons":"دستیاب موسم", "report_dataset":"ڈیٹا سیٹ", "report_location":"مقام دا حوالہ",
        "report_period":"رپورٹنگ دا عرصہ", "report_precipitation":"پچھلی اوسط بارش (ملی میٹر)",
        "report_temperature":"پچھلا اوسط درجہ حرارت (°C)", "report_forecast":"پیش گوئی دیاں قدراں",
        "report_analysis_mode":"تجزیے دا طریقہ", "report_ranking_status":"درجہ بندی دی حالت",
        "report_conditional_leader":"مشروط برتری", "report_candidate_order":"M05 امیدوار فصلاں دی ترتیب",
        "report_blockers":"رکاوٹ دیاں وجوہات", "report_calculation_class":"حساب دی درجہ بندی",
        "report_cultivated_acreage":"کاشت کیتا رقبہ", "report_base_profit":"بنیادی خالص منافع",
        "report_scenario_coverage":"منظرنامیاں دی کوریج", "report_evaluated_of":"وچوں جانچے گئے",
        "report_complete":"مکمل", "report_sensitivity":"حساسیت دی تبدیلی",
        "report_comparison":"M06 موازنہ", "report_comparable":"قابل موازنہ", "report_leader":"برتر فصل",
        "report_ties":"برابر فصلاں", "report_provenance":"ماخذی تفصیل", "report_module":"ماڈیول",
        "report_classification":"درجہ بندی", "report_source_ids":"ماخذ دیاں شناختاں", "report_dataset_id":"ڈیٹا سیٹ دی شناخت",
        "report_coverage":"کوریج", "report_expected":"متوقع", "report_observed":"مشاہدہ کیتا",
        "report_forecast_date":"پیش گوئی دی تاریخ", "report_precipitation_mm":"بارش (ملی میٹر)",
        "report_temperature_c":"درجہ حرارت (°C)", "report_minimum":"گھٹ توں گھٹ", "report_maximum":"ودھ توں ودھ",
        "report_status":"حالت", "report_value":"قدر", "report_unavailable":"دستیاب نئیں",
        "report_yes":"ہاں", "report_no":"نہیں", "report_acres":"ایکڑ", "report_pkr":"پاکستانی روپے",
    },
}
for _report_language, _report_values in _REPORT_LABELS.items():
    TRANSLATIONS[_report_language].update(_report_values)

_REPORT_EXTRA = {
    "English": {
        "report_title":"Rehbar Ai farm evidence report", "report_notice":"Read-only summary of validated local evidence. It is not a recommendation.",
        "report_generated":"Evidence generated", "report_prepared":"Report prepared (UTC)",
        "report_farm":"Farm profile", "report_knowledge":"Agricultural knowledge", "report_climate":"Climate",
        "report_rotation":"Crop rotation comparison", "report_economics":"Economic analysis",
        "report_sources":"Sources", "report_warnings":"Warnings", "report_limitations":"Limitations",
        "report_uncertainty":"Uncertainty", "report_omitted":"Evidence omitted",
        "report_abstain":"M05 abstained from ranking candidates.", "report_no_leader":"No leader is reported.",
        "report_rtl_note":"Right-to-left script shown in original form; source identifiers and scientific crop names are unchanged.",
        "report_key_module":"Module", "report_key_classification":"Classification", "report_key_source_ids":"Source IDs",
        "report_key_dataset_id":"Dataset ID", "report_key_dataset_checksum":"Dataset checksum", "report_key_status":"Status",
        "report_key_support":"Support", "report_key_transformation":"Transformation", "report_key_applicability_notes":"Applicability notes",
        "report_key_warnings":"Warnings", "report_key_limitations":"Limitations", "report_key_uncertainty":"Uncertainty",
        "report_key_assumption_ids":"Assumption IDs", "report_key_scenario_count":"Scenario count", "report_key_evaluated_count":"Evaluated count",
        "report_key_coverage_complete":"Coverage complete", "report_key_adjustment_pct":"Adjustment (percent)",
        "report_key_period_start":"Period start", "report_key_period_end":"Period end", "report_key_forecast_date":"Forecast date",
        "report_key_temperature_max_c":"Maximum temperature (°C)", "report_key_temperature_min_c":"Minimum temperature (°C)",
        "report_key_precipitation_mm":"Precipitation (mm)", "report_key_weather_code":"Weather code", "report_key_weather_description":"Weather description",
        "report_key_mean":"Mean", "report_key_count":"Count", "report_key_unit":"Unit", "report_key_expected":"Expected",
        "report_key_observed":"Observed", "report_key_coverage":"Coverage",
        "report_class_farmer_entered":"Farmer-entered", "report_class_documented":"Documented", "report_class_derived":"Derived",
        "report_class_synthetic":"Synthetic example", "report_class_forecast":"Forecast", "report_class_unavailable":"Unavailable",
        "report_ranking_unranked_evidence_first":"Ranking unavailable; evidence first", "report_ranking_ranking_unavailable":"Ranking unavailable",
        "report_ranking_no_clear_scenario_leader":"No clear scenario leader", "report_ranking_sensitive_scenario":"Scenario outcome is assumption-sensitive",
        "report_ranking_conditional_scenario_leader":"Conditional leader",
    },
    "اردو": {
        "report_title":"رہبر فارم شواہد رپورٹ", "report_notice":"مقامی تصدیق شدہ شواہد کا صرف مطالعہ؛ یہ سفارش نہیں ہے۔",
        "report_generated":"شواہد کی تاریخ", "report_prepared":"رپورٹ کی تیاری (UTC)",
        "report_farm":"فارم پروفائل", "report_knowledge":"زرعی معلومات", "report_climate":"آب و ہوا",
        "report_rotation":"فصلوں کا موازنہ", "report_economics":"معاشی تجزیہ", "report_sources":"ذرائع",
        "report_warnings":"تنبیہات", "report_limitations":"حدود", "report_uncertainty":"غیر یقینی",
        "report_omitted":"چھوڑے گئے شواہد", "report_abstain":"M05 نے فصلوں کی درجہ بندی سے گریز کیا۔",
        "report_no_leader":"کوئی برتر فصل درج نہیں۔", "report_rtl_note":"اردو رسم الخط دائیں سے بائیں دکھایا گیا ہے؛ ماخذ کی شناختیں اور سائنسی فصل نام اصل حالت میں ہیں۔",
        "report_key_module":"ماڈیول", "report_key_classification":"درجہ بندی", "report_key_source_ids":"ماخذ کی شناختیں",
        "report_key_dataset_id":"ڈیٹا سیٹ کی شناخت", "report_key_dataset_checksum":"ڈیٹا سیٹ کی جانچ قدر", "report_key_status":"حالت",
        "report_key_support":"تائید", "report_key_transformation":"تبدیلی", "report_key_applicability_notes":"اطلاق کی وضاحت",
        "report_key_warnings":"تنبیہات", "report_key_limitations":"حدود", "report_key_uncertainty":"غیر یقینی",
        "report_key_assumption_ids":"مفروضوں کی شناختیں", "report_key_scenario_count":"منظرناموں کی تعداد", "report_key_evaluated_count":"جانچے گئے منظرنامے",
        "report_key_coverage_complete":"کوریج مکمل", "report_key_adjustment_pct":"تبدیلی (فی صد)",
        "report_key_period_start":"مدت کا آغاز", "report_key_period_end":"مدت کا اختتام", "report_key_forecast_date":"پیش گوئی کی تاریخ",
        "report_key_temperature_max_c":"زیادہ سے زیادہ درجہ حرارت (°C)", "report_key_temperature_min_c":"کم سے کم درجہ حرارت (°C)",
        "report_key_precipitation_mm":"بارش (ملی میٹر)", "report_key_weather_code":"موسم کا کوڈ", "report_key_weather_description":"موسم کی کیفیت",
        "report_key_mean":"اوسط", "report_key_count":"تعداد", "report_key_unit":"اکائی", "report_key_expected":"متوقع",
        "report_key_observed":"مشاہدہ شدہ", "report_key_coverage":"کوریج",
        "report_class_farmer_entered":"کسان کا درج کردہ", "report_class_documented":"دستاویزی", "report_class_derived":"اخذ کردہ",
        "report_class_synthetic":"فرضی نمونہ", "report_class_forecast":"پیش گوئی", "report_class_unavailable":"دستیاب نہیں",
        "report_ranking_unranked_evidence_first":"درجہ بندی دستیاب نہیں؛ پہلے شواہد", "report_ranking_ranking_unavailable":"درجہ بندی دستیاب نہیں",
        "report_ranking_no_clear_scenario_leader":"منظرنامے میں واضح برتری نہیں", "report_ranking_sensitive_scenario":"نتیجہ مفروضوں سے حساس ہے",
        "report_ranking_conditional_scenario_leader":"مشروط برتری",
    },
    "پنجابی": {
        "report_title":"رہبر فارم ثبوت رپورٹ", "report_notice":"مقامی تصدیق شدہ ثبوت دا صرف خلاصہ؛ ایہہ سفارش نئیں۔",
        "report_generated":"ثبوت دی تاریخ", "report_prepared":"رپورٹ تیار (UTC)",
        "report_farm":"فارم پروفائل", "report_knowledge":"زرعی معلومات", "report_climate":"آب و ہوا",
        "report_rotation":"فصل گردشی موازنہ", "report_economics":"معاشی تجزیہ", "report_sources":"ذرائع",
        "report_warnings":"خبرداریاں", "report_limitations":"حداں", "report_uncertainty":"غیر یقینی",
        "report_omitted":"چھڈے ہوئے ثبوت", "report_abstain":"M05 نے فصل دی درجہ بندی توں گریز کیتا۔",
        "report_no_leader":"کوئی برتر فصل درج نئیں۔", "report_rtl_note":"شاہ مکھی پنجابی رسم الخط دائیں توں کھبے دکھایا جاندا اے؛ ماخذ دیاں شناختاں تے سائنسی فصل نام اصل حالت وچ نیں۔",
        "report_key_module":"ماڈیول", "report_key_classification":"درجہ بندی", "report_key_source_ids":"ماخذ دیاں شناختاں",
        "report_key_dataset_id":"ڈیٹا سیٹ دی شناخت", "report_key_dataset_checksum":"ڈیٹا سیٹ دی جانچ قدر", "report_key_status":"حالت",
        "report_key_support":"تائید", "report_key_transformation":"تبدیلی", "report_key_applicability_notes":"اطلاق دی وضاحت",
        "report_key_warnings":"خبرداریاں", "report_key_limitations":"حداں", "report_key_uncertainty":"غیر یقینی",
        "report_key_assumption_ids":"مفروضیاں دیاں شناختاں", "report_key_scenario_count":"منظرنامیاں دی گنتی", "report_key_evaluated_count":"جانچے گئے منظرنامے",
        "report_key_coverage_complete":"کوریج مکمل", "report_key_adjustment_pct":"تبدیلی (فی صد)",
        "report_key_period_start":"مدت دا آغاز", "report_key_period_end":"مدت دا اختتام", "report_key_forecast_date":"پیش گوئی دی تاریخ",
        "report_key_temperature_max_c":"ودھ توں ودھ درجہ حرارت (°C)", "report_key_temperature_min_c":"گھٹ توں گھٹ درجہ حرارت (°C)",
        "report_key_precipitation_mm":"بارش (ملی میٹر)", "report_key_weather_code":"موسم دا کوڈ", "report_key_weather_description":"موسم دی حالت",
        "report_key_mean":"اوسط", "report_key_count":"گنتی", "report_key_unit":"اکائی", "report_key_expected":"متوقع",
        "report_key_observed":"مشاہدہ کیتا", "report_key_coverage":"کوریج",
        "report_class_farmer_entered":"کسان ولوں درج", "report_class_documented":"دستاویزی", "report_class_derived":"اخذ کیتا",
        "report_class_synthetic":"فرضی نمونہ", "report_class_forecast":"پیش گوئی", "report_class_unavailable":"دستیاب نئیں",
        "report_ranking_unranked_evidence_first":"درجہ بندی دستیاب نئیں؛ پہلے ثبوت", "report_ranking_ranking_unavailable":"درجہ بندی دستیاب نئیں",
        "report_ranking_no_clear_scenario_leader":"منظرنامے وچ واضح برتری نئیں", "report_ranking_sensitive_scenario":"نتیجہ مفروضیاں توں حساس اے",
        "report_ranking_conditional_scenario_leader":"مشروط برتری",
    },
}
for _report_language, _report_values in _REPORT_EXTRA.items():
    TRANSLATIONS[_report_language].update(_report_values)

_REPORT_STRUCTURED_KEYS = {
    "analysis_type": ("Analysis type", "تجزیے کی قسم", "تجزیے دی قسم"),
    "factors": ("Factors", "عوامل", "عامل"),
    "negative": ("Negative change", "منفی تبدیلی", "منفی تبدیلی"),
    "positive": ("Positive change", "مثبت تبدیلی", "مثبت تبدیلی"),
    "profit_or_loss": ("Profit or loss", "منافع یا نقصان", "منافع یا نقصان"),
    "profit_change_from_base": ("Profit change from base", "بنیادی منافع سے فرق", "بنیادی منافع توں فرق"),
    "adjustment_pct": ("Adjustment (%)", "تبدیلی (فی صد)", "تبدیلی (فی صد)"),
    "yield": ("Yield", "پیداوار", "پیداوار"), "price": ("Price", "قیمت", "قیمت"),
    "cost": ("Cost", "لاگت", "خرچہ"), "base": ("Base", "بنیادی", "بنیادی"),
    "adverse": ("Adverse", "ناموافق", "ناموافق"), "favorable": ("Favorable", "موافق", "موافق"),
    "available": ("Available", "دستیاب", "دستیاب"), "metrics": ("Metrics", "پیمانے", "پیمانے"),
    "total_net_profit": ("Total net profit", "کل خالص منافع", "کل خالص منافع"),
    "provenance": ("Provenance", "ماخذی تفصیل", "ماخذی تفصیل"),
    "provenance_type": ("Provenance type", "ماخذ کی قسم", "ماخذ دی قسم"),
    "calculation_classification": ("Calculation classification", "حساب کی درجہ بندی", "حساب دی درجہ بندی"),
    "limitations": ("Limitations", "حدود", "حداں"), "assumptions": ("Assumptions", "مفروضے", "مفروضے"),
    "scenario_count": ("Scenario count", "منظرناموں کی تعداد", "منظرنامیاں دی گنتی"),
    "evaluated_count": ("Evaluated count", "جانچے گئے منظرنامے", "جانچے گئے منظرنامے"),
    "coverage_complete": ("Coverage complete", "کوریج مکمل", "کوریج مکمل"),
    "profit_range": ("Profit range", "منافع کی حد", "منافع دی حد"),
    "profit_difference_from_base": ("Profit difference from base", "بنیادی منافع سے فرق", "بنیادی منافع توں فرق"),
    "minimum": ("Minimum", "کم سے کم", "گھٹ توں گھٹ"), "maximum": ("Maximum", "زیادہ سے زیادہ", "ودھ توں ودھ"),
    "value": ("Value", "قدر", "قدر"), "unit": ("Unit", "اکائی", "اکائی"),
    "schema_version": ("Schema version", "ساخت کا ورژن", "ساخت دا ورژن"),
    "identity": ("Identity", "شناخت", "شناخت"),
    "catalog_identity": ("Catalog identity", "کیٹلاگ کی شناخت", "کیٹلاگ دی شناخت"),
    "catalog_version": ("Catalog version", "کیٹلاگ کا ورژن", "کیٹلاگ دا ورژن"),
    "dataset_identity": ("Dataset identity", "ڈیٹا سیٹ کی شناخت", "ڈیٹا سیٹ دی شناخت"),
    "district_id": ("District reference", "ضلع کا حوالہ", "ضلع دا حوالہ"),
    "season_id": ("Season identifier", "موسم کی شناخت", "موسم دی شناخت"),
    "selected_location": ("Selected location", "منتخب مقام", "چنیا مقام"),
    "location_type": ("Location type", "مقام کی قسم", "مقام دی قسم"),
    "location_substitution": ("Location substitution", "مقام کا متبادل", "مقام دا متبادل"),
    "reporting_window": ("Reporting window", "رپورٹنگ کی مدت", "رپورٹنگ دا عرصہ"),
    "historical_precipitation_mean_mm": ("Historical precipitation mean (mm)", "تاریخی اوسط بارش (ملی میٹر)", "پچھلی اوسط بارش (ملی میٹر)"),
    "historical_temperature_mean_c": ("Historical temperature mean (°C)", "تاریخی اوسط درجہ حرارت (°C)", "پچھلا اوسط درجہ حرارت (°C)"),
    "names": ("Crop names", "فصل کے نام", "فصل دے ناں"), "evidence": ("Evidence", "شواہد", "ثبوت"),
    "crop_family": ("Crop family", "فصل کا خاندان", "فصل دا خاندان"),
    "mvp_supported_seasons": ("Supported seasons", "دستیاب موسم", "دستیاب موسم"),
    "unavailable_fields": ("Unavailable fields", "غیر دستیاب خانے", "دستیاب نہ ہون والے خانے"),
    "baseline_crop_id": ("Baseline crop", "بنیادی فصل", "بنیادی فصل"),
    "analysis_mode": ("Analysis mode", "تجزیے کا طریقہ", "تجزیے دا طریقہ"),
    "ranking_status": ("Ranking status", "درجہ بندی کی حالت", "درجہ بندی دی حالت"),
    "candidate_results": ("Candidate results", "امیدوار فصلوں کے نتائج", "امیدوار فصلاں دے نتیجے"),
    "ordered_candidates": ("Ordered candidates", "ترتیب دیے گئے امیدوار", "ترتیب والے امیدوار"),
    "scenario_leader": ("Scenario leader", "منظرنامے کی برتر فصل", "منظرنامے دی برتر فصل"),
    "tied_candidates": ("Tied candidates", "برابر امیدوار فصلیں", "برابر امیدوار فصلاں"),
    "highest_index_candidate": ("Highest-index candidate", "سب سے زیادہ اشاریے والی فصل", "سب توں ودھ اشاریے والی فصل"),
    "evidence_references": ("Evidence references", "شواہد کے حوالے", "ثبوت دے حوالے"),
    "blocking_reason_codes": ("Blocking reason codes", "فیصلہ روکنے کی وجوہ کے کوڈ", "فیصلہ روکدیاں وجوہ دے کوڈ"),
    "synthetic": ("Synthetic example", "فرضی نمونہ", "فرضی نمونہ"), "base": ("Base case", "بنیادی صورت", "بنیادی صورت"),
    "scenarios": ("Scenarios", "منظرنامے", "منظرنامے"), "sensitivity": ("Sensitivity", "حساسیت", "حساسیت"),
    "crop_comparison": ("Crop comparison", "فصلوں کا موازنہ", "فصلاں دا موازنہ"),
    "profit_pkr": ("Profit (PKR)", "منافع (پاکستانی روپے)", "منافع (پاکستانی روپے)"),
    "acreage": ("Acreage", "رقبہ", "رقبہ"), "crop_id": ("Crop identifier", "فصل کی شناخت", "فصل دی شناخت"),
    "source_ids": ("Source identifiers", "ماخذ کی شناختیں", "ماخذ دیاں شناختاں"),
    "assumption_ids": ("Assumption identifiers", "مفروضوں کی شناختیں", "مفروضیاں دیاں شناختاں"),
    "forecast_values": ("Forecast values", "پیش گوئی کی قدریں", "پیش گوئی دیاں قدراں"),
    "classification": ("Classification", "درجہ بندی", "درجہ بندی"),
    "status": ("Status", "حالت", "حالت"),
}
for _key, _values in _REPORT_STRUCTURED_KEYS.items():
    for _language, _value in zip(("English", "اردو", "پنجابی"), _values):
        TRANSLATIONS[_language]["report_key_" + _key] = _value

_REPORT_MISC_LABELS = {
    "English": {"report_evidence":"Evidence", "report_soil_ph":"Soil pH", "report_unit":"Unit",
                "report_support_catalog_identity":"catalog identity"},
    "اردو": {"report_evidence":"شواہد", "report_soil_ph":"مٹی کا pH", "report_unit":"اکائی",
             "report_support_catalog_identity":"کیٹلاگ کی شناخت"},
    "پنجابی": {"report_evidence":"ثبوت", "report_soil_ph":"مٹی دا pH", "report_unit":"اکائی",
               "report_support_catalog_identity":"کیٹلاگ دی شناخت"},
}
for _report_language, _report_values in _REPORT_MISC_LABELS.items():
    TRANSLATIONS[_report_language].update(_report_values)

_REPORT_VALUES = {
    "evidence_first": ("Evidence first", "پہلے شواہد", "پہلاں ثبوت"),
    "hypothetical_scenario": ("Hypothetical scenario", "فرضی منظرنامہ", "فرضی منظرنامہ"),
    "one_factor_at_a_time": ("One factor at a time", "ایک وقت میں ایک عامل", "اک واری اک عامل"),
    "synthetic_demo": ("Synthetic demonstration", "مصنوعی مظاہرہ", "فرضی مظاہرہ"),
    "user_supplied": ("User supplied", "صارف کا درج کردہ", "صارف دا درج کیتا"),
    "documented_reference": ("Documented reference", "دستاویزی حوالہ", "دستاویزی حوالہ"),
    "mixed_source": ("Mixed sources", "مختلف ماخذ", "وکھ وکھ ماخذ"),
    "sourced": ("Source backed", "ماخذ سے ثابت", "ماخذ توں ثابت"),
    "derived": ("Derived", "اخذ کردہ", "اخذ کیتا"),
    "regional": ("Regional", "علاقائی", "علاقائی"),
    "zero adjustments": ("Zero adjustments", "کوئی تبدیلی نہیں", "کوئی تبدیلی نئیں"),
    "not a forecast": ("Not a forecast", "پیش گوئی نہیں", "پیش گوئی نئیں"),
    "synthetic": ("Synthetic", "مصنوعی", "فرضی"),
    "conditional scenarios": ("Conditional scenarios", "مشروط منظرنامے", "مشروط منظرنامے"),
    "one variable at a time": ("One variable at a time", "ایک وقت میں ایک متغیر", "اک واری اک متغیر"),
}
for _key, _values in _REPORT_VALUES.items():
    for _language, _value in zip(("English", "اردو", "پنجابی"), _values):
        TRANSLATIONS[_language]["report_value_" + _key] = _value
