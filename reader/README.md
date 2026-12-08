# Private record reader

This is a single-patient prototype independent of VA. It has two separate modes. The free cloud demo serves fictional data. The local reader can import records already downloaded by their authorized owner. Neither grants access to a VA account.

## Free Render demo

Use https://record-reader-c47b91.onrender.com/demo/mcp as a Streamable HTTP MCP URL with no authentication, only for fictional examples. Try "List the example medication." Do not enter patient details. The public tools read two hardcoded examples and cannot access the private database. The service may take time to wake up.

The real reader path is /mcp. It fails closed until configured. The cloud wrapper refuses production mode. Free Render instances can sleep and lose local files, grants and browser state. No always-on sync, durable patient storage, or production security review is included in that deployment.

## Local use now

Use Python 3.12 on a trusted machine with encrypted storage. From this directory run

    python -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m unittest -q
    .venv/bin/python bridge.py init
    .venv/bin/python bridge.py import /absolute/path/to/export.zip
    .venv/bin/python bridge.py status
    .venv/bin/python bridge.py search "search term"

On Windows use .venv/Scripts/python.exe. Supply the existing structured archive containing Prescriptions.csv, other CSVs and Originals/BlueButton.txt. Alternatively import the VA Blue Button plain text file for text search. Medication paging for offline data requires Prescriptions.csv. Text PDFs are supported separately. Images and scanned PDFs need separate review. The reader does not interpret imaging pixels. Live prescriptions use MedicationRequest with referenced Medication lookups where supported. The R4 specification does not list a patient MedicationStatement search. Imports include overlapping excerpts and repeated reports. Counts are segments, not unique diagnoses. Use separate VA_DIR directories for every person. Never import records into a shared account.

For an MCP client supporting stdio, configure command as the absolute path to the virtual environment Python and arguments as the absolute path to bridge.py followed by stdio. This works locally without VA developer credentials. A hosted ChatGPT connection needs an accessible HTTPS endpoint. See https://developers.openai.com/apps-sdk/build/auth/ and check app availability in your workspace.

## VA test authorization

Request Patient Health API sandbox credentials at https://developer.va.gov/explore/api/patient-health using the authorization code grant. For the cloud demo register exactly

    https://record-reader-c47b91.onrender.com/callback

For local testing register http://127.0.0.1:8765/callback if accepted or forward a registered HTTPS /callback securely to that loopback port and set VA_REDIRECT. Request offline_access, launch/patient, openid, profile and the patient read scopes listed in bridge.py. Confirm the assigned endpoints, supported patient searches and scopes against the current VA docs. Use only VA test identities in sandbox.

For local use provide VA_CLIENT_ID and VA_CLIENT_SECRET through a secret manager. Run bridge.py login in a private terminal. Complete VA consent in the browser. Run bridge.py sync then status. The optional watch command attempts a full refresh every 24 hours while the process runs. Use one writer only. Failed categories retain earlier copies marked stale. Unsupported attachments are counted. Some notes, non-VA fills, imaging, restricted records and other portal data may be absent. Verify clinically important facts against originals. Do not treat prescription orders as evidence of current use.

## Cloud sandbox owner configuration

Use a trusted OAuth provider with authorization code, PKCE, discovery, RS256 JWT access tokens, and a dedicated API audience. Register ChatGPT as a confidential static client using the exact callback shown by ChatGPT. Keep this callback distinct from the VA callback. Restrict the provider app to the approved owner. Configure the provider to issue the records.read scope and azp or client_id. Enable refresh grants if needed.

Set these secrets and settings in Render, never in chat or source control.

- VA_CLIENT_ID and VA_CLIENT_SECRET from the sandbox application
- VA_KEY generated with Python Fernet.generate_key().decode()
- SETUP_SECRET from secrets.token_urlsafe(48)
- OIDC_ISSUER and JWKS_URL from the provider
- OWNER_SUB for the single approved reader
- CHAT_CLIENT_ID matching the registered ChatGPT client
- MCP_URL set to https://record-reader-c47b91.onrender.com/mcp

The first four settings alone enable the VA test. The remaining five enable private MCP. Redeploy. Open /setup, enter SETUP_SECRET from the hosting dashboard, and authorize a fictional VA test patient. In ChatGPT web, if supported, add /mcp with OAuth and the static client credentials from the identity provider. Test inventory, search, record and medications. A cloud test sync occurs on callback only. Reauthorize if storage resets. Do not put real records on this test host.

## Production boundaries

Apply for VA production approval and complete the required review and demonstration. Obtain explicit patient authorization. The local CLI supports VA_ENV=production with separately approved credentials. Use a separate private VA_DIR, set the same environment for every command and test against the approved configuration. Live interoperability is unverified. No Login.gov password or cookie is stored.

Before any remote production use, arrange approved persistent encrypted storage, independent key management, stable scheduling, restricted access, audit and retention controls, a privacy review, revocation handling and deployment testing. Check the host and receiving app's terms. Free Render local disk is unsuitable. Do not expose the local reader directly to the internet. The optional http command binds to loopback for a separately secured HTTPS proxy with the OAuth settings above.

The vault encrypts record and grant payloads with Fernet. Local init puts a key beside the database unless VA_KEY overrides it. Protect that key separately for stronger isolation. Source files stay unchanged. Queries and results can contain identifiers. The number mask is incomplete and is not de-identification. An authorized MCP client can read the entire imported history. Disable request logging at proxies, especially callback query strings. Never share a connector or publish a vault.

To disconnect, stop watch, revoke the connected app at VA and revoke the reader at the identity provider. Run bridge.py disconnect to remove the local live snapshot and grant. Imported records, backups and prior chat output remain. For full local removal securely dispose of the dedicated vault and copies according to your retention policy. The patient binding remains until a fresh directory is used.

References

- https://developer.va.gov/explore/api/patient-health/authorization-code
- https://developer.va.gov/production-access/prepare-for-and-complete-a-demo
- https://www.va.gov/resources/connected-apps-faqs/
- https://render.com/docs/free
