# EDITH 1.2.1 • Obsidian edition

The dashboard runs locally. EDITH Brain stores your business notes. Optional account credentials and Chrome profile links stay separate. Knowledge, task requests, decision records and the optional Telegram cursor are ordinary Markdown. No database, model, hosted service or Obsidian plugin is required. Obsidian can remain closed.

## 1.2 · Guided campaign and strategy reviews

With 1.1 already installed, quit EDITH with Command-Q, run `git pull --ff-only` from the EDITH checkout and reopen `~/Applications/EDITH.app`. The dashboard badge should read **1.2.1 · REVIEW**. The native shell stays at 0.9.1.

1. Type or dictate “Review Google Ads performance for profile Example” or “Tinjau Meta Ads untuk profil Example”. Click **Plan task** under the command bar. Use your linked business name at the end. For an unknown name, choose a profile explicitly. Questions about both platforms or neither open a strategy worksheet without a launch option.
2. Optionally preview and approve opening the site. Verify the signed-in account, period, currency and attribution in Chrome. Enter spend, attributed revenue and conversions manually. Use 0 only for a known zero. ROAS divides revenue by spend and cost per conversion divides spend by conversions. A zero denominator shows N/A. EDITH cannot read the live page, confirm your account or change campaigns in this workflow.
3. Check any relevant Skills, Lessons or Strategy excerpts. Matches use keywords across the vault and can belong to another business. Confirm the inputs, then **Draft report**. Calculations and drafting work offline. **Analyze locally** asks LM Studio for suggestions.
4. **Prepare ChatGPT request** copies the original assignment, figures, facts and checked excerpts into the separate editor. Remove sensitive information including profile names in the assignment. Later edits to the worksheet do not update this copy. Only **Review & send** followed by confirmation sends a question. Copy any advice you accept into the report yourself.
5. Edit and **Save to Reports**. Optionally save a correction to Lessons for future matching. Unsaved work lasts only in the current window.

For an isolated Chrome check, run `.venv-voice/bin/python -B check_review.py` with Playwright and Chrome installed. It uses a temporary vault and simulates model calls and business launches.

## 1.1 · Ask locally, review a ChatGPT handoff

For Mac installs with the 0.9.1 native shell, quit EDITH and run the following from the checkout. The Python dependency is needed once per machine.

```sh
git pull --ff-only
uv pip install --python .venv-voice/bin/python 'PyJWT[crypto]>=2.12,<3'
open "$HOME/Applications/EDITH.app"
```

1. In **ChatGPT assistance · Local first**, click **Continue with ChatGPT**. Use your system browser to review the OpenAI account, workspace and plan permission. Return to EDITH and choose an available model. The account catalog determines which models are available. A ChatGPT subscription alone does not guarantee a particular model or access.
2. **Ask** still uses LM Studio. EDITH suggests a second opinion when the model flags uncertainty, is unavailable, or the question matches common strategy and revenue terms. The suggestion is heuristic and may miss errors. Disable suggestions for this window with the checkbox. Use **Ask ChatGPT for help** on a local answer at any time.
3. The editor starts with the question only. Add the relevant figures or a sanitized summary if needed. Remove guest data, credentials and private details. **Review & send** shows the exact text, model and account. Only confirmation sends the text to ChatGPT. A previous draft is preserved. There is no automatic upload of notes, voice, screenshots or history. This flow does not read existing ChatGPT conversations.
4. Cloud advice cannot run actions. **Draft note in EDITH Brain** copies the question and response into an editable note, limited to 4,000 characters. Check it before clicking Remember. Clear the editor separately from local chat.
5. Eligible requests use your plan or available credits. Use **Manage usage** to review limits. A window's completed request and token counts are estimates of activity, not your remaining allowance. There is no automatic fallback to the separate paid Astra API. Limit errors require a manual retry.

The implementation follows [Sign in with ChatGPT for local apps](https://developers.openai.com/siwc/token-sharing-open-source). The app accepts authorization on a temporary loopback port for three minutes. It stores account registrations and renewable tokens in an owner-only local file at `~/Library/Application Support/EDITH/ChatGPT/accounts.json` outside the checkout. This file is not encrypted by EDITH. Do not share it or copy it to the vault. **Sign out** clears the selected account's local tokens and attempts remote revocation. The account label and registration stay available for reconnecting. Manage access in ChatGPT Settings to disconnect remotely.

## Guided Booking.com rate reports

The 1.2 dashboard runs in the existing 0.9.1 Mac shell. Quit EDITH, pull this update and reopen the installed app. The title bar can still say 0.9.1. Check the **1.2.1 · REVIEW** badge in the dashboard. This update does not require a new signature. For this release the build script also skips a redundant default build when the checkout, shell version and Swift sources match. An explicit build destination always rebuilds.

1. Choose **Mac controls → Booking.com · Rate report → Plan check**. Set your profile, hotel, stay dates and occupancy, then click **Preview**. The Blue Karma guest-rate commands below also start this workflow with **Ask**.
2. Optionally select one saved Skill and generate a checklist using LM Studio. Review the stay and click **Approve once** within two minutes. This opens the guest page in Chrome. The checklist is guidance only.
3. Check the property, signed-in account, dates, occupancy, taxes and rate terms in Chrome. EDITH cannot read the live tab or confirm availability. If the stay is unavailable or mismatched, discard the report. For a matching stay, enter the full stay total in whole IDR or use a tightly cropped screenshot to select a candidate amount. Verify all digits and the price basis manually.
4. Enter room terms, confirm the verification box and click **Save to Reports**. EDITH calculates the rounded nightly average and writes a new Markdown note. The approved stay is fixed, and the report can be saved once within an hour. Unfinished reports are session-only. Queue and Telegram remain separate.

## Optional GPT-6.3 Astra advice

The default Ask button and procedure generation still use LM Studio. The optional cloud panel requires separate OpenAI API access and billing. Quit EDITH before starting an API session from the checkout.

```sh
./mac/astra.sh
```

Enter the API key at the hidden Terminal prompt. Keep Terminal open. No key is written to the repository or vault. Quit EDITH and launch normally to disable cloud advice. Keep API keys out of chat, screen recordings and shared files.

Expand **GPT-6.3 Astra · Optional cloud advice** below local chat. Review each paid request. Only the text in that separate field goes to the Responses API, up to 1,600 characters with a 1,200 output-token cap. No automatic retry, tools, microphone, history or vault uploads. The connector uses `store=false`. OpenAI API data policies still apply. Never submit credentials, guest information or confidential business data without authorization. Model replies are displayed as plain text and cannot approve actions.

## Desktop control on Mac

Open **Mac controls → Desktop control · One action**. Start with **Practice window**. Select a button press or enter a sample campaign name for an empty field. Click **Preview practice**. The floating review panel expires after 30 seconds. **Approve once** updates the sample window. Try Cancel as well. Practice uses EDITH’s own controls and requires no additional permissions.

For a live test, prepare a harmless labelled control in another application. Select **Live Mac window → Accessibility settings**. Only enable EDITH if you trust this local build. Accessibility is a broad macOS permission. Disable it again in System Settings → Privacy & Security → Accessibility when no longer needed. Rebuilding the locally signed app may require granting access again.

For a quick test, open Calculator in Basic mode and clear the display. In EDITH choose **Live Mac window → Test Calculator 8**. EDITH brings Calculator forward and looks for its 8 button directly without a timer. Confirm that the preview shows Calculator and 8, then click **Approve once** while Calculator stays in front. If no panel appears, read the status beneath Desktop control. EDITH returns to practice after each attempt.

1. Select **Live Mac window** and pick a press or a one-line fill (up to 240 UTF-16 units). Never enter credentials or sensitive data.
2. Click **Start 7s timer**, switch to the intended window and hold the pointer over the target. EDITH checks the control under the pointer once when the countdown ends.
3. Review the app, window title, control and proposed text. Verify the actual business profile and account yourself. A press can publish, purchase or change data, and a field can auto-save. Cancel if uncertain.
4. Click **Approve once** or **Cancel**. The menu bar also has **Cancel desktop action** for pending actions. EDITH rechecks the target and uses macOS Accessibility to press a labelled button or link, or set a writable empty field. Unsupported controls are skipped. Check the result before retrying. Completed actions cannot be undone by cancelling.

The live control defaults back to practice. It does not use global keyboard events, the clipboard, screenshots, model output or recorded procedures. No automatic replay is enabled.

## Draft a procedure with LM Studio

Open **Mac controls → Draft a procedure · Local AI**. Select one to four Skills from the same business and workflow, up to 4,000 characters total. Learning sessions from 0.7.1 appear here automatically. Expand a selection by checking it, then review its contents before submitting. Add any missing details in the clarification field and choose English or Indonesian.

Click **Draft procedure**. This explicitly sends the selected Skills and clarification to the local LM Studio model independently of the chat memory checkbox. Keep sensitive information out. The draft stays in the dashboard until you choose **Save as new Skill**. Check observations, proposed steps, missing details and approvals. Correct errors directly or change the clarification and regenerate. Regeneration uses selected notes and clarification only. Changing selections does not edit an existing draft.

Saving creates a separate Markdown file with source names. To recall it later, enable Use vault notes in Ask and mention the procedure title. Retrieval uses keyword matches and short excerpts. Open the saved Skill for the full text. This feature never launches a site or runs a procedure.

## Learning mode on Mac

Use the native app on macOS 14 or newer. In Mac controls, enter a task name and click **Choose window**. Select one separate work window with sample data. Keep credentials, bookings, guest names and unrelated tabs out of that window. Switching tabs in the same window changes what EDITH sees. Microphone wake mode stops when you begin.

While the menu bar shows EDITH LEARNING, Apple Vision scans changed frames at most about once every four seconds. Only predefined English and Indonesian topics such as campaigns, photos, availability and budget reach the draft. EDITH does not save screenshots, raw OCR, clicks or keystrokes. No model call is made during observation. Short steps can be missed and sidebar text can look like activity.

Click **Stop learning** in the dashboard or EDITH menu. Closing the window stops learning too. A session ends after ten minutes and the draft is limited to 35 observations. Review the order, remove unrelated topics, and add exact steps and business rules. **Discard** clears the draft. **Save to Skills** writes the edited text into the local Obsidian vault. With Use vault notes checked, ask a question containing the task name for later recall. This is searchable reference memory. It does not retrain Qwen or give the note permission to perform actions.

## Business profiles on Mac

Open **Business profiles** or click **Manage profiles** inside an ads review. Open `chrome://version` in the intended Chrome window. If Profile Path ends in `Default`, click **Use Default**. Otherwise paste the full Profile Path or pick the matching folder from the list. EDITH checks standard Chrome folders on this Mac and shows the selected folder before you confirm. The new link becomes available immediately in an open review. Select it there explicitly. Enter a unique business name, click **Link profile** and confirm. Unlink removes only the EDITH mapping. Your profile links stay in the ignored local JSON file. Site accounts can change within a profile. Verify the account before making changes.

## EDITH.app on Mac

For an existing installation with the Mac voice environment and Xcode Command Line Tools, quit EDITH first (including any Terminal dashboard). From the checkout, run

```sh
git pull --ff-only && ./mac/build.sh && open "$HOME/Applications/EDITH.app"
```

For a fresh installation, follow the Mac voice setup below first. The locally signed Swift app embeds the dashboard in WebKit and starts its own loopback Python service. Keep this checkout and its .venv-voice folder in place. Rebuild if the checkout moves. Finder launches use the default vault alongside edith.py and may lack Terminal environment variables. If prompted, grant access to the project folder. No Chrome extension is required.

Close the window to stop listening and keep the service available. Use the EDITH menu bar item or Command+1 to reopen it. Hey EDITH is opt-in while the dashboard is visible. The menu links to Microphone settings. Command+Q stops EDITH and its service. Apps and sites already opened stay open. Recent actions shows the last eight decisions or errors in this dashboard session.

Select a Chrome profile in Mac controls for Chrome, guest rates or any business shortcut. You can also type “Open Google Ads in Chrome profile Example” or “Buka Canva dengan profil Example”. The selection lasts until changed or the dashboard reloads. “Let Chrome choose” leaves routing to Chrome. A named profile must have a local mapping and an existing Chrome Preferences file. EDITH checks the mapping again on approval. Check the account inside the site before working. EDITH cannot verify the signed-in business identity or operate arbitrary desktop controls.

## Booking.com guest rates on Mac

Use Ask or Enter for a named-profile guest rate search. Example command in Indonesian

    Buka Chrome dengan nama profile Example dan buka Booking.com, cek harga Blue Karma Seminyak tanggal 24 Januari 2027

The English version also works with “Open Chrome profile Example and check Booking.com prices for Blue Karma Seminyak on 24 January 2027”. The date is check-in. The preview defaults to one night and two adults with no children in one room. Review the preview. Cancel to edit the fields in Mac controls, then preview again. Other properties require the guest rates form and return Booking.com search results. The ordinary Open Booking.com shortcut still opens the partner extranet.

For named profiles, create chrome-profiles.local.json beside edith.py with a local mapping like `{"Example":"Profile 3"}`. Verify the exact final folder name in chrome://version in that profile. Update it if the Chrome profile changes. Never commit this file. An unrecognized profile name does not trigger a launch.

Approval opens an IDR guest search only. Chrome handles the session. Confirm the profile avatar and occupancy. The dashboard cannot read an existing Chrome tab automatically. To check prices back in EDITH, use Shift+Command+4 to capture just the selected rate, then choose Read prices from a screenshot in the guest rates form. Requires Swift and macOS Vision. OCR returns unverified amounts, possibly including old prices. Compare with the actual page.

## Mac controls and Chrome rehearsal

The Mac controls panel is separate from the practice queue. Enter “Open Booking.com” or “Buka kalkulator” and press Enter. Voice input follows the same route. Alternatively select a shortcut and click Preview. Check the exact target and click Approve once. Cancel or Escape discards it. Approvals expire after two minutes, are single-use and reset when EDITH restarts. Opening a preview stops wake mode. Re-enable it manually if needed.

- Launch Calculator, Obsidian or Chrome. Website shortcuts open the Booking.com extranet, Agoda YCS, Google Ads, Google Analytics, Meta Ads Manager or Canva in your usual Chrome profile. Existing sessions may already be signed in. EDITH reports whether macOS accepted the request. It cannot verify account access or site contents.
- Promotion demo fills and verifies an offline sample form in a temporary Chrome window. Enter whole IDR rates and a 1–99 percent discount. The result rounds down to whole rupiah and compares the discounted rate with the minimum. It excludes fees, taxes, commissions and stacked discounts. No data goes to an OTA. The test window closes automatically.
- Only named shortcuts are supported. AI replies, Telegram messages, notes and practice approvals cannot trigger these actions. EDITH has no arbitrary desktop access.

For a new Mac checkout, install Google Chrome and add Playwright to the environment from Mac voice controls with `uv pip install --python .venv-voice/bin/python playwright==1.66.1`. No additional browser download is required.

## Hey EDITH on Mac

Open the dashboard in Chrome, select EN or ID, enable Speak replies if desired, then choose Enable Hey EDITH. Allow microphone access when prompted. Wait for the listening indicator.

- Say “Hey EDITH, what do you know about me?” as one sentence.
- Or say “Hei EDITH”, wait for “Yes?”, then ask “Siapa nama saya?” within nine seconds.
- Stop or Disable Hey EDITH releases the microphone. Switching tabs, changing language or reloading also turns it off. Re-enable it explicitly for each session. The Mac must be awake and this tab visible.
- This mode uses local Whisper to transcribe short speech segments on this Mac. It may use extra CPU and battery. It checks for a direct address at the start of a phrase after a brief silence. Speech segments are processed in memory. Unmatched speech is discarded. It can miss the phrase or activate accidentally. Named Open commands route to a preview only.
- A recognized question goes directly to local Ask, including the selected vault context. Anyone nearby could ask questions or hear private replies. Use in a private room. Uncheck Use vault notes to limit what is shared. Audio never authorizes a task, edits memory or activates an approval.
- Keep the command field clear. For longer requests or noisy rooms, use the regular microphone and review your transcript before submitting.

## Mac voice controls

Choose EN (Samantha) or ID (Damayanti). Click the microphone, grant permission to this local tab, speak, and click the mic again. Recording ends after 45 seconds. Stop cancels. Check the transcript and press Ask. Voice never submits a job by itself. Use Read aloud on one reply or enable Speak replies for this session. Stop interrupts playback. Select your preferred language before asking.

EDITH sends microphone clips to its loopback server. Faster Whisper small runs locally. Clips stay in memory, and the built-in Mac voices use temporary WAV files removed after synthesis. No online transcription fallback. You can still type without microphone permission. A new local port may require fresh microphone permission.

For a fresh Apple Silicon checkout with uv, prepare the optional voice environment once from the project directory. The model preparation step requires a download if uncached.

```sh
uv venv --python 3.12 .venv-voice
uv pip install --python .venv-voice/bin/python faster-whisper==1.2.1
.venv-voice/bin/python -c 'from faster_whisper import WhisperModel; WhisperModel("small", device="cpu", compute_type="int8")'
```

Launch normally with `python3 edith.py`. On macOS it selects this environment if present. If playback fails, check that Samantha and Damayanti are available in macOS.

## Ask EDITH with LM Studio on Mac

Load a local chat model in LM Studio. A starting option is Qwen3.5 4B MLX 4-bit with 4096 context. Start LM Studio’s local server on 127.0.0.1 port 1234. Leave network sharing off. If you require an API token, set EDITH_LM_TOKEN in your shell before starting EDITH. Keep it out of the vault and Git.

1. Start EDITH and check the LM Studio panel. Click Reconnect after starting or changing your model.
2. Select the model, click What do you know about me? and press Ask. Enter also asks by default. Queue is for practice tasks. Remember still prepares a draft.
3. Use vault notes searches the seven note groups except Conversations by keyword and favors Memory for personal questions. It sends at most three 750-character excerpts and the last two chat turns to the local server. Check Notes supplied for the actual sources. Answers may be inaccurate.
4. Click Draft note to copy a response into the note editor. Review it and click Remember only if you want to keep it. Clear chat or reload to discard the dashboard transcript. Changing the vault toggle also clears it. LM Studio may have its own logs. No paid fallback, external account actions, automatic memory writes or task execution.

## Run

1. Extract the whole package into a private writable folder. Use Python 3.11 or later.
2. On Mac, launch Start-EDITH.command or run `python3 edith.py` in that folder. Windows users can open Start-EDITH.cmd. Keep the terminal running and use the browser tab it opens. Keep its temporary address private. Ctrl+C stops the server.
3. In Obsidian choose Open folder as vault and select EDITH Brain. On a fresh source checkout, start EDITH first to create an empty vault. The ZIP includes example notes.
4. Type “Remember: Always check mobile discounts” in the command field, press Queue, review the draft, select Strategy and click Remember. You can also write directly in the memory panel. Search for “discounts”. Edit the file in Obsidian and check the result after three seconds.
5. To correct or remove knowledge, edit or delete its Markdown file in Obsidian. Deleting a note does not remove backups. The dashboard searches top-level Markdown files in the seven knowledge folders. It does not index nested folders or summarize conversations automatically. Search is literal. Skills are instructions for humans, never executable code.

## Mac vault check and manual transfers

In the Brain panel, expand **Vault location & transfer** and click **Show in Finder**. Use that folder in Obsidian. The timestamp reports the last successful local read. Finding Obsidian settings does not verify remote synchronization.

To test both directions, save a note in Memory, edit the same file in Obsidian, then search for the changed words in EDITH. Allow three seconds for refresh. The dashboard removes the session key from its address bar on load. Restart the server to invalidate the previous key. Reopening a copied URL in another tab does not authenticate it.

**Export ZIP** downloads Home.md and top-level Markdown in the seven knowledge folders, Tasks and Decisions. This is a private plaintext snapshot. It excludes hidden files, subfolders, attachments, plugins, Obsidian settings and the Telegram cursor. Use a separate backup for the full vault.

**Preview ZIP** compares a trusted EDITH export with this local vault. Import adds missing files only. Changed files stay untouched. A renamed or deleted file can return as a missing file. Review the list carefully. Do not edit the vault during transfer. If interrupted, preview again. Limits are 3,000 files and 16 MiB compressed and uncompressed. File transfer is manual. No cloud service is connected.

## Share one vault

Use a dedicated vault. Sync only EDITH Brain with one service and keep local copies available. If you move the vault, set EDITH_VAULT to the full local vault path on each device before launching, or use a folder named EDITH Brain next to each copy of edith.py. Confirm the displayed path. Never use a public repo for syncing. Back up separately. On a new device wait for downloads before launching. Test both directions with a disposable note. No sync service is configured by this package.

Each request and each decision has a separate filename. Editing a request invalidates its decision. Conflicting decisions show a warning after sync. Keep conflicted records for review and queue a fresh task. Do not rely on synced files for locking, real-time approvals or proof of identity. Anyone who can write to the folder can edit these records. All actions are practice only. No worker runs, even during 18:00–22:00 WITA. A future live version should designate Windows as the only executor and require local verification before writes.

## Privacy and compatibility

Use test data. Vault contents are plaintext. Keep credentials, guest records and private financial data out. Voice input may use a browser transcription provider. No paid model calls. The previous 0.1 browser and SQLite data are untouched and not imported.

Optional Telegram sandbox: configure EDITH_OWNER_ID with your numeric private user ID and EDITH_BOT_TOKEN as a local environment secret on only one device. Run edith.py from that environment. Never put tokens in the vault. Send text or /pending. Use /approve ID.VERSION or /reject ID.VERSION with the full reference shown. Telegram commands require the polling computer to be online and messages are handled by Telegram.

Run `python3 test_brain.py` to test using disposable vaults.

## Terminal installation and updates

Install Git and Python 3.11+ first. For a private repository, sign in to GitHub with an account that has access. On a new computer, open Terminal or PowerShell in your preferred parent directory and run once:

```sh
git clone https://github.com/akanaradigitalsolutions-cmd/EDITH.git
cd EDITH
git config pull.ff only
```

Skip cloning if you already have a Git checkout. Run the following from inside the EDITH directory after stopping the server with Ctrl+C:

```sh
git pull --ff-only
```

After a successful update, start the app with `python3 edith.py` on macOS or `py -3 edith.py` on Windows. If Git refuses to update, run `git status` and inspect changes before proceeding. Keep your own edits and avoid forcing a reset.

Git updates the application only. EDITH Brain and local settings are ignored. A new checkout creates a blank vault on first launch unless EDITH_VAULT points to your existing local copy. Back up the vault separately.
