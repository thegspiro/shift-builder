from playwright.sync_api import expect


def day_email(page):
    page.get_by_role("button", name="Generate This Day's Email").click()
    return page.locator("#emailContent").inner_text()


def week_email(page):
    page.get_by_role("button", name="Generate Full Week Email").click()
    return page.locator("#emailContent").inner_text()


def open_day(page, index):
    page.locator(".day-tab").nth(index).click()


def rename(page, index, name):
    field = page.locator("#teamList input").nth(index)
    field.fill(name)
    field.press("Enter")


def remove(page, index):
    page.locator(".team-member").nth(index).get_by_role("button").click()


def test_initial_load(app):
    fields = app.locator("#teamList input")
    expect(fields).to_have_count(4)
    assert [fields.nth(i).input_value() for i in range(4)] == ["Kelly", "Gabriel", "Stef", "April"]
    expect(app.locator(".day-tab")).to_have_count(5)
    expect(app.locator("#weekLabel")).to_have_text("Week of Dec 7 – Dec 11, 2026")
    expect(app.locator(".day-tab.active")).to_contain_text("Mon")


def test_day_email_lists_assignments_and_default_coverage(app):
    app.select_option("#sel_early", "Kelly")
    app.select_option("#sel_mid1", "Gabriel")
    app.select_option("#sel_mid2", "Stef")
    app.select_option("#sel_late", "April")
    text = day_email(app)
    assert text.startswith("Monday")
    assert "* EARLY: Kelly - Wires" in text
    assert "* MID: Gabriel/Stef - Papers/Randoms" in text
    assert "* LATE: April - Wires" in text


def test_week_email_applies_default_coverage_to_unopened_days(app):
    text = week_email(app)
    assert "Monday/Wednesday\n* EARLY: (TBD) - Wires" in text
    assert "Tuesday/Thursday\n* EARLY: (TBD) - Papers" in text
    assert "Friday\n* EARLY: (TBD) - Randoms" in text
    assert "(none)" not in text


def test_day_notes_in_email_and_split_week_grouping(app):
    app.fill("#dayNotes", "POTUS presser at 2pm")
    assert "* NOTES: POTUS presser at 2pm" in day_email(app)
    text = week_email(app)
    assert "Monday/Wednesday" not in text
    assert "Wednesday\n* EARLY: (TBD) - Wires" in text
    assert text.count("* NOTES: POTUS presser at 2pm") == 1


def test_user_text_is_escaped(app):
    rename(app, 0, "K<b>elly")
    app.select_option("#sel_early", label="K<b>elly")
    app.fill("#note_early", "<b>BOLD</b> & <i>tag</i>")
    app.fill("#dayNotes", "<img src=x onerror=alert(1)>")
    app.fill("#defPapers", "<script>bad()</script>")
    text = day_email(app)
    assert "* EARLY: K<b>elly - Wires  (Note: <b>BOLD</b> & <i>tag</i>)" in text
    assert "* NOTES: <img src=x onerror=alert(1)>" in text
    assert "<script>bad()</script>" in text
    content = app.locator("#emailContent")
    for tag in ("b", "i", "img", "script"):
        expect(content.locator(tag)).to_have_count(0)
    preview = app.locator("#emailPreview")
    assert "(Note: <b>BOLD</b> & <i>tag</i>)" in preview.get_attribute("data-text")
    assert "<b>BOLD</b>" not in preview.get_attribute("data-html")


def test_rename_preserves_assignments(app):
    app.select_option("#sel_early", "Kelly")
    open_day(app, 2)
    app.select_option("#sel_late", "Kelly")
    rename(app, 0, "Kelly B")
    expect(app.locator("#sel_late")).to_have_value("Kelly B")
    text = week_email(app)
    assert "* EARLY: Kelly B - Wires" in text
    assert "* LATE: Kelly B - Wires" in text
    assert "Kelly -" not in text


def test_rename_blank_entry_does_not_claim_unassigned_shifts(app):
    app.select_option("#sel_early", "Kelly")
    rename(app, 1, "")
    rename(app, 1, "Gabe")
    expect(app.locator("#sel_late")).to_have_value("")
    assert "Gabe" not in week_email(app)


def test_rename_duplicate_entry_does_not_transfer_shifts(app):
    app.get_by_role("button", name="+ Add Member").click()
    app.get_by_role("button", name="+ Add Member").click()
    app.select_option("#sel_early", "New Member")
    rename(app, 5, "Zed")
    expect(app.locator("#sel_early")).to_have_value("New Member")
    text = day_email(app)
    assert "* EARLY: New Member - Wires" in text
    assert "Zed" not in text


def test_removing_member_clears_their_assignments(app):
    app.select_option("#sel_early", "Kelly")
    app.select_option("#sel_mid1", "Gabriel")
    open_day(app, 2)
    app.select_option("#sel_late", "Kelly")
    remove(app, 0)
    expect(app.locator("#teamList input")).to_have_count(3)
    expect(app.locator("#sel_late")).to_have_value("")
    text = week_email(app)
    assert "Kelly" not in text
    assert "* MID: Gabriel/(TBD) - Papers/Randoms" in text


def test_removing_duplicate_member_keeps_assignments(app):
    app.get_by_role("button", name="+ Add Member").click()
    app.get_by_role("button", name="+ Add Member").click()
    app.select_option("#sel_early", "New Member")
    remove(app, 5)
    expect(app.locator("#sel_early")).to_have_value("New Member")
    assert "* EARLY: New Member - Wires" in day_email(app)


def test_cannot_remove_below_two_members(app):
    for _ in range(3):
        remove(app, 0)
    expect(app.locator("#teamList input")).to_have_count(2)


def test_staffing_levels_and_day_override(app):
    app.locator("#weekStaffingBtns").get_by_role("button", name="2 People").click()
    expect(app.locator("#sel_mid1")).to_have_count(0)
    text = day_email(app)
    assert "* EARLY: (TBD) - All outlets" in text
    assert "* LATE: (TBD) - All outlets" in text
    assert "MID" not in text

    app.locator("#weekStaffingBtns").get_by_role("button", name="3 People").click()
    expect(app.locator("#sel_mid1")).to_have_count(1)
    expect(app.locator("#sel_mid2")).to_have_count(0)

    open_day(app, 2)
    app.locator("#dayStaffingBtns").get_by_role("button", name="4 People").click()
    expect(app.locator("#sel_mid2")).to_have_count(1)
    text = week_email(app)
    assert "Monday/Wednesday" not in text
    assert "Wednesday\n* EARLY: (TBD) - Wires" in text
    assert "* MID: (TBD)/(TBD) - Papers/Randoms" in text
    assert "* MID: (TBD) - Papers/Randoms" in text

    open_day(app, 4)
    expect(app.locator("#sel_mid2")).to_have_count(0)


def test_friday_rules(app):
    open_day(app, 4)
    expect(app.locator(".shift-card").last).to_contain_text("10:00 AM")
    expect(app.locator(".friday-note").first).to_contain_text("10 AM")
    text = day_email(app)
    assert text.startswith("Friday")
    assert "Moves to RR/POTUS speaking once Late-shift person logs on" in text
    assert "* LATE: (TBD) - Takes early-shift person's outlets once logged on" in text


def test_state_persists_across_reload(app):
    app.select_option("#sel_early", "Kelly")
    app.fill("#dayNotes", "Remember the presser")
    app.fill("#defWires", "AP, Reuters")
    app.locator("#weekStaffingBtns").get_by_role("button", name="3 People").click()
    rename(app, 3, "Ann")
    app.reload()
    expect(app.locator("#sel_early")).to_have_value("Kelly")
    expect(app.locator("#dayNotes")).to_have_value("Remember the presser")
    expect(app.locator("#defWires")).to_have_value("AP, Reuters")
    expect(app.locator("#sel_mid2")).to_have_count(0)
    expect(app.locator("#teamList input").nth(3)).to_have_value("Ann")


def test_week_navigation_keeps_weeks_separate(app):
    app.get_by_role("button", name="→", exact=True).click()
    expect(app.locator("#weekLabel")).to_have_text("Week of Dec 14 – Dec 18, 2026")
    app.select_option("#sel_early", "Stef")
    app.get_by_role("button", name="←", exact=True).click()
    app.get_by_role("button", name="←", exact=True).click()
    expect(app.locator("#weekLabel")).to_have_text("Week of Nov 30 – Dec 4, 2026")
    app.get_by_role("button", name="This Week").click()
    expect(app.locator("#weekLabel")).to_have_text("Week of Dec 7 – Dec 11, 2026")
    expect(app.locator("#sel_early")).to_have_value("")
    app.get_by_role("button", name="→", exact=True).click()
    expect(app.locator("#sel_early")).to_have_value("Stef")


def test_copy_to_clipboard(app, browser_name, context):
    if browser_name == "chromium":
        context.grant_permissions(["clipboard-read", "clipboard-write"])
    app.select_option("#sel_early", "Kelly")
    day_email(app)
    app.get_by_role("button", name="Copy to Clipboard").click()
    expect(app.locator("#copyFeedback")).to_be_visible()
    if browser_name == "chromium":
        copied = app.evaluate("navigator.clipboard.readText()")
        assert "* EARLY: Kelly - Wires" in copied
