"""Standalone dashboard check with a disposable vault and mocked external services."""
import os
import tempfile
import threading
from unittest.mock import patch


def check():
    from playwright.sync_api import sync_playwright, expect
    import brain, edith, mac_actions, local_ai, hotel_lookup, chatgpt_plan

    brain.init()
    brain.save("Skills", "Meta Ads\nCheck weekly spend")
    brain.save("Memory", "Private unrelated details")
    chrome=brain.VAULT/"Chrome"
    for folder in ("Profile 2","Default"):
        (chrome/folder).mkdir(parents=True)
        (chrome/folder/"Preferences").touch()
    links=brain.VAULT/"links.json"
    links.write_text('{"Example":"Profile 2"}')
    with (
        edith.ThreadingHTTPServer(("127.0.0.1", 0), edith.Handler) as server,
        patch.multiple(hotel_lookup, CHROME=chrome, MAPPING=links),
        patch.object(mac_actions, "launch", return_value="Mock launch") as launch,
        patch.object(chatgpt_plan, "handle", return_value=dict(accounts=[], active="")) as cloud,
        patch.object(local_ai, "models", return_value=["local"]),
        patch.object(local_ai, "complete", return_value="Check attribution [NEEDS_HELP]") as model,
        sync_playwright() as driver
    ):
        edith.host = "127.0.0.1:" + str(server.server_port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = driver.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", errors.append)
        page.goto("http://" + edith.host + "/#" + edith.KEY)
        page.wait_for_function("catalog && memories.some(m=>m.name.startsWith('Meta Ads'))")
        page.fill("form input", "Tinjau Meta Ads untuk profil Example")
        page.click("#startReview")
        expect(page.locator("#reviewProfile")).to_have_value("Example")
        page.click("#reviewOpen")
        page.click("#decline")
        expect(page.locator("#actionStatus")).to_have_text("Cancelled.")
        launch.assert_not_called()
        page.click("#reviewOpen")
        page.click("#approveAction")
        expect(page.locator("#actionStatus")).to_have_text("Mock launch")
        assert launch.call_args.args[1]["directory"] == "Profile 2"
        for key, text in dict(Period="July", Spend="0", Revenue="500", Count="0").items():
            page.fill("#review"+key, text)
        assert page.inner_text("#reviewTotals").count("N/A") == 2
        page.check("#reviewVerified")
        page.fill("#reviewSpend", "100")
        assert not page.is_checked("#reviewVerified")
        page.fill("#reviewCount", "4")
        page.check("#reviewRefs input")
        page.check("#reviewVerified")
        page.click("#reviewDraft")
        page.click("#reviewLocal")
        expect(page.locator("#reviewStatus")).to_contain_text("second opinion")
        assert "5.00×" in page.input_value("#reviewReport")
        assert "IDR 25.00" in page.input_value("#reviewReport")
        assert "Private unrelated" not in str(model.call_args)
        page.click("#reviewCloud")
        assert "Check weekly spend" in page.input_value("#planText")
        assert "Check attribution" not in page.input_value("#planText")
        assert all(c.args[0]["action"] == "planStatus" for c in cloud.call_args_list)
        page.click("#reviewSave")
        page.fill("#reviewLesson", "Check attribution window")
        page.click("#reviewLearn")
        expect(page.locator("#reviewStatus")).to_contain_text("Lesson saved")
        for group in ("Reports", "Lessons"):
            assert len(list(brain.records(group))) == 1
        page.on("dialog", lambda dialog: dialog.accept())
        page.fill("form input", "Review Google Ads profile Unknown")
        page.click("#startReview")
        page.click("#reviewOpen")
        launch.assert_called_once()
        page.click("#reviewManage")
        expect(page.locator("#profileStatus")).to_contain_text("2 profiles found")
        page.fill("#folderID", str(chrome/"Profile 2"))
        expect(page.locator("#detected")).to_have_value("Profile 2")
        page.fill("#folderID", "/somewhere/else/Default")
        expect(page.locator("#detected")).to_have_value("")
        page.click("#useDefault")
        expect(page.locator("#detected")).to_have_value("Default")
        page.fill("#businessName", "New Hotel")
        page.click("#linkProfile")
        expect(page.locator("#profileStatus")).to_contain_text("Linked New Hotel")
        assert hotel_lookup.mappings()=={"Example":"Profile 2","New Hotel":"Default"}
        expect(page.locator("#reviewProfile")).to_have_value("")
        page.select_option("#reviewProfile", "New Hotel")
        page.click("#reviewOpen")
        expect(page.locator("#actionDetail")).to_contain_text("New Hotel")
        page.click("#decline")
        launch.assert_called_once()
        page.fill("form input", "Analyze revenue strategy")
        page.click("#startReview")
        expect(page.locator("#reviewSite")).to_be_hidden()
        page.fill("#reviewFacts", "Weekday occupancy 35%")
        page.check("#reviewVerified")
        page.click("#reviewDraft")
        assert "35%" in page.input_value("#reviewReport")
        assert not errors, errors
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as vault:
        os.environ["EDITH_VAULT"] = vault
        check()
        print("Guided review passed")
