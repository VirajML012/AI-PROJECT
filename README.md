# Student Voice • Python pilot

Adults can test seven English prompts using fictional answers in English, Gujarati, Hindi, Marathi, Telugu, Tamil, Kannada or Malayalam. Faculty questions, participant information, contact and retention policy still need approval before real collection. The site has no emergency monitoring.

## Windows quick start

1. Extract into a new folder. Leave your previous project, its .env, and data untouched. Install 64-bit Python 3.11 or 3.12 with Add to PATH checked.
2. Double-click START_WINDOWS.bat. The first run needs internet to install dependencies. Alternatively open the project folder in VS Code, choose Terminal → New Terminal → Command Prompt and run the following commands.

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe setup_local.py
.venv\Scripts\python.exe server.py
```

3. Open http://127.0.0.1:8000 in Chrome or Edge. Select a language, continue, review consent, then start. Copy the private recovery code to resume or delete. Wait for Saved before leaving. Review original text and English before submission. A skipped question clears its text.
4. Visit http://127.0.0.1:8000/?research and enter ADMIN_TOKEN from the newly generated .env. Download CSV or Excel after submission. Keep .env private and backed up separately. Never send it to anyone. .env.example is only a template.
5. Ctrl+C stops local testing. Double-click the launcher next time. No second terminal or tunnel is necessary. Local records in data/student-v3.sqlite3 are separate from cloud records and earlier versions. No earlier responses are imported.

## Speech and translation

Browser dictation can send speech to the browser vendor. Device Whisper downloads code from jsDelivr and a multilingual model from Hugging Face, which needs broadband and sufficient device memory. It tries both transcription and English translation. Check the microphone permission, then try another option or type if needed. A browser with built-in Translator support may translate text. Other languages can be entered manually or marked pending. Never rely on unreviewed translations for sensitive decisions.

For optional server CPU Whisper on Windows run `.venv\Scripts\python.exe -m pip install -r requirements-local.txt` then set LOCAL_WHISPER=1 in .env and restart. The first use downloads the model. One inference runs at once with two waiting slots. Keep this disabled on small free hosts. Record up to 90 seconds per clip for Whisper. Audio stays in working memory during processing. The app does not persist recordings.

Optional Groq cloud fallback requires a separate server-side GROQ_API_KEY and participant permission. Add it only to .env locally or to Render environment settings online. Review vendor retention, policies and quotas first. No billing upgrade is automatic in this code. Default limits of 95 requests per UTC day and 9 per minute per operation cannot cover 840 cloud answers. Browser or device processing, typed corrections and manual English are available. Never enable a paid plan if your budget is zero.

## Hosted operation

A deployed site uses its own HTTPS address and continues independently of the laptop. Use /?research on that address for the dashboard. In Supabase Authentication → Users, create the designated researcher using the configured RESEARCHER_EMAIL and a unique password. Ensure the account is email-confirmed. Set RESEARCHER_UID on Render to the matching user UUID to pin the identity. Use the app user password for hosted sign-in. Never enter a database, university, or hosting account password here. There is no student login. SURVEY_CODE optionally restricts starts. The researcher session expires after ten minutes of API inactivity. Exports include all submitted surveys. Protect downloaded files and delete separate copies on withdrawal.

### Fresh deployment only

Skip this section for an existing configured deployment. Never rerun migrations or replace keys on a working project.

1. Use a dedicated free Supabase project. Generate two independent secrets locally with Python. Keep the first two outputs in a password manager. The third output is the RPC token digest.
```bat
python -c "import secrets,hashlib; t=secrets.token_hex(32); print(secrets.token_hex(32)); print(t); print(hashlib.sha256(t.encode()).hexdigest())"
```
2. In the Supabase SQL editor use supabase.sql, replacing TOKEN_DIGEST with only the third output. Keep student_voice out of the exposed schema list. Direct table access is denied to API users. The RPC requires a separate backend token. Never put the first two outputs in SQL.
3. Configure Supabase Auth as above. Use Render's free Docker Web Service with the repo root and /health, or render.yaml. Set SURVEY_KEY_V1 to output one, SURVEY_RPC_TOKEN to output two, SUPABASE_URL to the project URL, SUPABASE_PUBLISHABLE_KEY to the publishable API key, RESEARCHER_EMAIL and RESEARCHER_UID as above. Set an optional class SURVEY_CODE. Secrets belong in the environment only. For custom domains set PUBLIC_ORIGIN to the exact HTTPS origin without any path. One web process is expected. Free services can sleep or hit quotas.
4. Confirm the root opens and test every language on actual devices. Use an adult fictional pilot, check autosave, skip, resume, submission, downloads and withdrawal before sharing. Check provider limits before each class. Do not publish the researcher password or any recovery codes.

## Maintenance

Edit survey.json for the seven English questions before a new pilot. The ten required fields include student name, enrollment number, course / department, semester, gender, religion, age, country, state and city. These can identify students. The class access code is checked separately and excluded from exports. Older records retain their age group in a separate column. Set SURVEY_CODE in the local .env and restart to require a local code. Changing their controls also requires editing frontend/main.tsx. Use a new consent version when updating questions and keep old cohorts separate. Developer rebuild only, from frontend run npm install then npm run build. Compiled files and licenses are included.

Run `python -m unittest discover -s tests -v` in an activated virtual environment. Tests isolate data in a temporary database and mock provider responses. The load exercise uses 70 synthetic sessions with 10 threads, 12 saves per person and an 840-row workbook. It does not measure hosted latency, speech accuracy or simultaneous microphone usage.

Survey content is encrypted using AES-GCM. IDs, timestamps, completion flags, versions and quota counters are operational metadata. The server can decrypt responses. Protect the hosting accounts with MFA. Keep the encryption key backed up privately or data may become unrecoverable. Withdrawal removes the active record. Backups, exported files and any vendor processing require their own retention procedure. Obtain institutional approval, a clear contact channel, informed consent and a retention schedule before collecting real student information.


## Location update

The Windows launcher installs country-state-city 0.1.0 and generates a local class code in .env if missing. Keep existing .env and data together when upgrading. The hosted code is managed separately on Render. Country, state and city selections use the bundled dependency's directory. Missing cities require a typed name. Locations are self-reported. For regions without subdivisions choose the provided fallback. Existing drafts retain their original profile. All ten details are required for new participants, including identifying and sensitive data. Use fictional details until the collection plan and consent have been reviewed.

## Language downloads

Sign in, choose All languages or a single language, then Download CSV or Download Excel. Counts refer to submitted surveys, not unique individuals. Files have one row per question including skips. Search affects only the displayed list. Column J holds age in years and N holds 18–20, 21–24 or 25+. Older responses with only a range keep that range and have no invented age. Religion includes a custom entry and Prefer not to say. Keep all identifiable exports private.

## Manage survey records

In the researcher dashboard choose Submissions or Drafts. Search and open one record. Check the ID, time and progress before confirming deletion. Deletion removes the entire record including profile and answers from the active database. The recovery code stops working. Earlier downloads must be handled separately. Changed records require a refresh. Drafts are never exported. Drafts started under the earlier privacy notice show only an ID, time, language and progress.

For existing hosted installations, upgrade the student_voice.process function using CREATE OR REPLACE FUNCTION with the definition in supabase.sql before deploying the new app. Do not rerun the initial table setup. Local installations require no database migration.

## Seven-emotion study • coding and export

This is an adaptation of the supplied ISEAR table and coding notes. The short English prompts and translated choices are new. Have fluent speakers and faculty review the wording before collecting real data. Use fictional scenarios for the pilot. Keep names and identifying details out of the situation description.

After signing in, choose a language or All languages. ISEAR CSV and ISEAR Excel both follow the supplied 42-column order, including VERBAL after RELA. Each row is one confirmed situation in a submitted study. Drafts, skips and old 12-question surveys do not supply study rows. Full CSV and Excel retain the original and English text, language, personal details, skips and earlier submissions. Study ID and Record key link the two files. Treat both as private.

- EMOT and Field1 use the prompt the participant answered. The order is 1 joy, 2 fear, 3 anger, 4 sadness, 5 disgust, 6 shame, 7 guilt. These are prompted labels. Review for conflicting or mixed emotions before training a model.
- SIT uses the confirmed original text. No automatic language substitution. The server escapes potential spreadsheet formulas.
- ID and SUBJ use the same stable numeric survey identifier. MYKEY is ten times this number plus EMOT. Values identify a survey, so separate surveys by one student get different IDs.
- CITY and COUN are stable local numeric identifiers derived from the country/state/city combination and country respectively. Their numbers are not comparable to the source geography numbers. Use the full export to look up locations. NEUTRO and STATE are blank because their meanings are unverified. STATE is unrelated to the geographic state field.
- SEX uses 1 male, 2 female. AGE is age in years. RELI uses 1 Protestant, 2 Catholic, 3 Jewish, 4 Hindu, 5 Buddhist, 6 Indigenous or tribal, 7 other, 8 no religion or atheist. Unclassified gender and declined religion are blank. Use the dropdown for listed religions. Unlisted free text maps to other.
- PRAC, FOCC, MOCC and FIEL use the order of choices in survey.json starting at 1. Missing or declined background answers are stored as zero internally and exported blank in ISEAR.
- WHEN, LONG, INTS and COPING start at 1. Field3 repeats LONG and Field2 repeats INTS. MOVE and TEMPER start at -1. VERBAL and all other appraisal scales start at 0. See survey.json under follow.en for the exact ordered options in each question.
- Reaction indexes start at zero. ERGO counts 0–3, TROPHO 4–6, EXPRES 6–11, PARAL 13–15. EXP1, EXP2, EXP10 flag 7, 6, 12 respectively. Crying contributes to two scores. Index 16 means none and cannot be combined with other selections.
- Existing 12-question drafts keep their original prompts on recovery. Old responses cannot be reliably converted into missing ratings. The application never imports sample participants into the live database.
