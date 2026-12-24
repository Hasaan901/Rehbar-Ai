# Independent deployment security review

Recommendation REJECT for unrestricted public deployment, 40/100. Controlled local use is a separate decision.

Public health returned HTTP 200 in 0.289 seconds from `/_stcore/health`. No profile page or live records were inspected. Source review confirms the following access-control gap under the documented default configuration. No live mutations were attempted.

Critical — no application authentication or per-user authorization found in app.py or views. `views/farm_profile.py:142–143,176` lists global profiles and displays names. `storage/farm_repository.py:68–71` selects every profile. `views/farm_profile.py:200–208` allows deletion after a UI confirmation, and `storage/farm_repository.py:89–96` deletes by UUID without ownership checks. `config.py:12` defaults to one shared SQLite database. A public user who reaches the application can therefore access and modify shared farm records. Exposure of actual private records was not tested. No further public probing was performed.

Major — no application rate limit found in inspected source. `services/assistant.py:10–23,95–105` restricts inference to loopback and rejects redirects, but this does not provide user access control or per-user quotas. Public users may consume shared local resources.

The checked-in `.streamlit/config.toml` does not disable XSRF or CORS. Effective deployed settings, Cloudflare access policies, tunnel origin configuration and external authentication could not be verified from source. Streamlit browser session state does not establish ownership of database records. SQLite uses parameterized values and transactions for deletion and activation. Public export privacy and assistant context controls do not secure the farm management interface.

Required before unrestricted access — establish and independently verify authentication, ownership checks on every read/write, isolation of stored profiles, rate and resource limits, and effective tunnel access controls. Restrict public access until verified. No production changes made.

## Isolated reproduction

verify_shared_store.py launched a separate loopback Streamlit process with a temporary SQLite database and two independent Chromium browser contexts. Both sessions could see the same synthetic profile. The second session confirmed deletion and the repository verified the record was removed. See shared_store_verification.json and shared_store_verification.log. This confirms the application-level authorization defect without accessing the live database. Two initial harness attempts failed due to a missing required fixture field and database initialization timing; their logs are retained. External tunnel authentication remains unverified.
