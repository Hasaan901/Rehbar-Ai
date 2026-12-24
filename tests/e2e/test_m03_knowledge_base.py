from playwright.sync_api import expect

from storage.farm_repository import FarmRepository
from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import choose, ensure_signed_in, get_e2e_repository, input_value, language_to, nav_to, screenshot, selected_option_text


def test_m03_three_languages_catalog_and_punjabi_farm_workflow(page, application):
    external_requests = []
    generation_requests = []
    page.on("request", lambda request: external_requests.append(request.url) if not request.url.startswith(("http://127.0.0.1:", "http://localhost:")) else None)
    page.on("request", lambda request: generation_requests.append(request.url) if "/api/generate" in request.url else None)
    ensure_signed_in(page, application)
    expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible()
    repo = get_e2e_repository(application)
    # The session-level app fixture is shared with M02 browser regression. Clear
    # only its test-owned temporary database so M03 starts from a known empty state.
    for existing in repo.list_profiles():
        repo.delete_profile(existing.id)
    screenshot(page, SCREENSHOTS_DIR, "overview_english.png")
    language_to(page, "اردو")
    expect(page.get_by_role("heading", name="بہتر فصلیں۔", exact=False)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "overview_urdu.png")
    language_to(page, "پنجابی")
    expect(page.get_by_role("heading", name="چنگیاں فصلاں،", exact=False)).to_be_visible()
    expect(page.get_by_role("radio", name="پنجابی", exact=True)).to_be_checked()
    expect(page.locator("main.kisan-overview")).to_have_attribute("dir", "rtl")
    expect(page.locator("main.kisan-overview")).to_have_attribute("lang", "pa")
    screenshot(page, SCREENSHOTS_DIR, "overview_punjabi.png")
    page.set_viewport_size({"width": 390, "height": 844})
    screenshot(page, SCREENSHOTS_DIR, "overview_punjabi_mobile.png")
    page.set_viewport_size({"width": 1440, "height": 1000})

    nav_to(page, "فصلاں دی ادلا بدلی")
    library = page.get_by_text("فصل دی معلومات", exact=True)
    library.click()
    for name in ("کنک", "چھولے", "سرہوں", "جھونا", "مکئی", "مونگ"):
        expect(page.get_by_text(name, exact=False).first).to_be_visible()
    assert page.locator('[data-testid="stExpander"] bdi[dir="ltr"]').count() > 0
    expect(page.get_by_text("450–650", exact=False).first).to_be_visible()
    expect(page.get_by_text("ایہہ لائبریری فصل دی درجہ بندی نئیں کردی۔", exact=True).first).to_be_visible()
    expect(page.get_by_text("Punjab Agriculture Department chickpea sowing recommendations press release", exact=False)).to_be_visible()
    expect(page.get_by_text("Reliable information is unavailable", exact=False)).to_have_count(0)
    screenshot(page, SCREENSHOTS_DIR, "crop_knowledge_punjabi.png")
    screenshot(page, SCREENSHOTS_DIR, "crop_source_details.png")
    language_to(page, "English")
    nav_to(page, "Crop Rotation")
    page.get_by_text("Crop Knowledge Library", exact=True).click()
    expect(page.get_by_text("This library does not rank crops.", exact=True).first).to_be_visible()
    expect(page.get_by_text("450–650", exact=False).first).to_be_visible()
    expect(page.get_by_text("15 Oct – 15 Nov", exact=False).first).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "crop_knowledge_english.png")
    language_to(page, "اردو")
    nav_to(page, "فصلوں کی گردش")
    page.get_by_text("فصلوں کی زرعی معلومات", exact=True).click()
    expect(page.get_by_text("450–650", exact=False).first).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "crop_knowledge_urdu.png")

    language_to(page, "پنجابی")
    expect(page.get_by_role("heading", name="اگلی فصل دا منصوبہ", exact=True)).to_be_visible(timeout=10_000)
    nav_to(page, "فارم پروفائل")
    expect(page.get_by_role("heading", name="تہاڈے کھیت دی معلومات", exact=True)).to_be_visible(timeout=10_000)
    screenshot(page, SCREENSHOTS_DIR, "farm_profile_punjabi.png")
    input_value(page, "کھیت دا ناں", "M03 Demo Farm")
    choose(page, "ابتدائی ضلع", "فیصل آباد")
    input_value(page, "کھیت دا رقبہ (ایکڑ)", "3.5")
    choose(page, "پچھلی فصل", "جھونا")
    choose(page, "اگلا موسم", "ربیع (سردیاں دا موسم)")
    choose(page, "آبپاشی دی سہولت", "تھوڑی آبپاشی: سہولت اے پر محدود")
    choose(page, "مٹی دی بناوٹ", "میرا")
    input_value(page, "پورے موسم دا کل بجٹ (روپے)", "50000")
    page.get_by_role("button", name="کھیت دی معلومات محفوظ کرو", exact=True).click()
    expect(page.get_by_role("heading", name="کھیت دی معلومات بدلو", exact=True)).to_be_visible(timeout=10_000)
    profiles = repo.list_profiles()
    assert len(profiles) == 1, page.locator("[data-testid='stAlert']").all_text_contents()
    farm = profiles[0]
    assert farm.district_id == "faisalabad" and farm.previous_crop == "rice"
    assert farm.next_season == "rabi" and repo.get_active_profile().id == farm.id
    expect(page.get_by_text("M03 Demo Farm", exact=False).first).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "farm_saved_punjabi.png")

    # Populate a complete unsaved draft and prove translated widgets keep stable domain values.
    input_value(page, "کھیت دا ناں", "M03 Draft Farm")
    choose(page, "ابتدائی ضلع", "بہاولپور")
    input_value(page, "کھیت دا رقبہ (ایکڑ)", "4.25")
    choose(page, "مقام دی تفصیل", "اپنے نقشے دے نقاط")
    input_value(page, "عرض بلد (اعشاری درجے)", "31.2")
    input_value(page, "طول بلد (اعشاری درجے)", "72.1")
    choose(page, "پچھلی فصل", "ہور")
    input_value(page, "ہور فصل دا ناں", "Cotton")
    choose(page, "اگلا موسم", "خریف (گرمی تے مون سون دا موسم)")
    choose(page, "آبپاشی دی سہولت", "پکی آبپاشی: باقاعدہ پانی")
    choose(page, "مٹی دی بناوٹ", "چکنی")
    input_value(page, "مٹی دی جانچ دا pH (چاہو تے)", "6.2")
    input_value(page, "پورے موسم دا کل بجٹ (روپے)", "75000")
    draft_baseline = repo.get_profile(farm.id)
    assert draft_baseline == farm
    expected_labels = {
        "English": ("Pilot district", "Custom coordinates", "Other", "Kharif", "Reliable", "Clayey"),
        "اردو": ("ابتدائی ضلع", "اپنے نقاط درج کریں", "دیگر", "خریف", "قابلِ اعتماد", "چکنی"),
        "پنجابی": ("ابتدائی ضلع", "اپنے نقشے دے نقاط", "ہور", "خریف", "پکی آبپاشی", "چکنی"),
    }
    for language, farm_nav in (("English", "Farm Profile"), ("اردو", "فارم پروفائل"), ("پنجابی", "فارم پروفائل"), ("English", "Farm Profile")):
        language_to(page, language)
        nav_to(page, farm_nav)
        assert page.get_by_role("radio", name=farm_nav, exact=True).is_checked()
        assert repo.get_profile(farm.id) == draft_baseline
        assert len(repo.list_profiles()) == 1 and repo.get_active_profile().id == farm.id
        district_label, location_label, crop_label, season_label, irrigation_label, soil_label = expected_labels[language]
        for label, expected in ((district_label, "Bahawalpur" if language == "English" else "بہاولپور"),
                                (location_label, expected_labels[language][1]),
                                ("Previous crop" if language == "English" else "پچھلی فصل", crop_label),
                                ("Upcoming season" if language == "English" else "اگلا موسم" if language == "پنجابی" else "آنے والا موسم", season_label),
                                ("Irrigation access" if language == "English" else "آبپاشی" if language == "اردو" else "آبپاشی دی سہولت", irrigation_label),
                                ("Soil texture" if language == "English" else "مٹی کی ساخت" if language == "اردو" else "مٹی دی بناوٹ", soil_label)):
            assert expected in selected_option_text(page, label), (language, label, selected_option_text(page, label))
        farm_name_label = "Farm name" if language == "English" else "فارم کا نام" if language == "اردو" else "کھیت دا ناں"
        acreage_label = "Farm acreage (acres)" if language == "English" else "فارم کا رقبہ (ایکڑ)" if language == "اردو" else "کھیت دا رقبہ (ایکڑ)"
        expect(page.get_by_label(farm_name_label, exact=True)).to_have_value("M03 Draft Farm")
        expect(page.get_by_label(acreage_label, exact=True)).to_have_value("4.25")
    expect(page.get_by_label("Farm name", exact=True)).to_have_value("M03 Draft Farm")
    expect(page.get_by_label("Farm acreage (acres)", exact=True)).to_have_value("4.25")
    expect(page.get_by_label("Latitude (decimal degrees)", exact=True)).to_have_value("31.2")
    expect(page.get_by_label("Longitude (decimal degrees)", exact=True)).to_have_value("72.1")
    expect(page.get_by_label("Describe the other crop", exact=True)).to_have_value("Cotton")
    expect(page.get_by_label("Soil-test pH (optional)", exact=True)).to_have_value("6.2")
    expect(page.get_by_label("Total seasonal farm budget (PKR)", exact=True)).to_have_value("75000")
    assert "Bahawalpur" in (page.get_by_role("combobox", name="Pilot district").get_attribute("aria-label") or "")
    assert "Other" in (page.get_by_role("combobox", name="Previous crop").get_attribute("aria-label") or "")
    assert "Kharif" in (page.get_by_role("combobox", name="Upcoming season").get_attribute("aria-label") or "")

    # Invalid farm submit must retain the stored row and show translated feedback.
    language_to(page, "پنجابی")
    nav_to(page, "فارم پروفائل")
    input_value(page, "کھیت دا رقبہ (ایکڑ)", "0")
    page.get_by_role("button", name="کھیت دی معلومات بدلو", exact=True).click()
    expect(page.get_by_text("صفر توں ودھ درست رقبہ لکھو۔", exact=False).last).to_be_visible()
    assert repo.get_profile(farm.id).acreage == farm.acreage
    screenshot(page, SCREENSHOTS_DIR, "farm_validation_punjabi.png")
    input_value(page, "کھیت دا رقبہ (ایکڑ)", "4.25")
    page.get_by_role("button", name="چنا کھیت مٹاؤ", exact=True).click()
    expect(page.get_by_text("“M03 Demo Farm” مٹاؤ؟ ایہہ واپس نئیں ہوسکدا۔", exact=True)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "farm_delete_confirmation_punjabi.png")
    page.get_by_role("button", name="کھیت رہن دیو", exact=True).click()
    assert repo.get_profile(farm.id) is not None and len(repo.list_profiles()) == 1

    # Third language to English to Urdu and back: stored IDs and farm identity are stable.
    language_to(page, "English")
    nav_to(page, "Farm Profile")
    language_to(page, "اردو")
    nav_to(page, "فارم پروفائل")
    language_to(page, "پنجابی")
    nav_to(page, "فارم پروفائل")
    assert len(repo.list_profiles()) == 1
    assert repo.get_profile(farm.id).previous_crop == "rice"
    assert repo.get_active_profile().id == farm.id
    assert not external_requests, f"Unexpected external requests: {external_requests}"
    assert not generation_requests, f"Unexpected model inference requests: {generation_requests}"
