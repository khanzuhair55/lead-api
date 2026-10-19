"""Read-only auth handshake: prove the token still works and say who it runs as.

Written to verify that renaming the Salesforce integration user's username
(zuhair@airotone.com -> airtable@airotone.com) did not disturb the nightly sync.
Client Credentials never sends a username, so this should be a no-op — but it
resolves the Run As identity from Salesforce rather than assuming it.

Writes nothing. Token grant, a Lead describe, and a userinfo lookup, all GETs.

Usage:
    python scripts/oneoff/sf_auth_dryrun.py

Exit 0 = token granted and the resolved username matches EXPECTED_USERNAME.
Exit 1 = anything else; the raw Salesforce response is printed verbatim.
"""

import sys

import requests

import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from sf_auth_test import SF_API_VERSION, sf_authenticate  # noqa: E402

EXPECTED_USERNAME = "airtable@airotone.com"


def fail(step, url, status, body, hint=None):
    print(f"\nFAIL at {step}")
    print(f"  url:    {url}")
    print(f"  status: {status}")
    print("  raw response body:")
    print(body if body else "    (empty)")
    if hint:
        print(f"\n  note: {hint}")
    sys.exit(1)


def main():
    # 1. Token grant.
    try:
        access_token, instance_url = sf_authenticate()
    except requests.HTTPError as e:
        r = e.response
        fail(
            "step 1 (token grant)",
            r.url if r is not None else "(unknown)",
            r.status_code if r is not None else "(none)",
            r.text if r is not None else str(e),
        )
    print("step 1 (token grant):    OK")
    print(f"  instance_url:  {instance_url}")
    print(f"  token length:  {len(access_token)} chars (not printed)")

    headers = {"Authorization": f"Bearer {access_token}"}

    # 2. Token validity, against the object the sync actually upserts into.
    describe_url = f"{instance_url}/services/data/{SF_API_VERSION}/sobjects/Lead/describe"
    r = requests.get(describe_url, headers=headers, timeout=30)
    if r.status_code != 200:
        fail("step 2 (Lead describe)", describe_url, r.status_code, r.text)
    described = r.json()
    print("\nstep 2 (Lead describe):  OK")
    print(f"  object:        {described.get('label')} ({described.get('name')})")
    print(f"  fields:        {len(described.get('fields', []))}")

    # 3. Who is this token running as?
    userinfo_url = f"{instance_url}/services/oauth2/userinfo"
    r = requests.get(userinfo_url, headers=headers, timeout=30)
    if r.status_code != 200:
        fail(
            "step 3 (userinfo)",
            userinfo_url,
            r.status_code,
            r.text,
            hint=(
                "step 2 passed, so the token itself is valid. A 403 here usually means "
                "the External Client App is missing the identity/openid scope — a scope "
                "gap, not a consequence of the username rename."
            ),
        )
    info = r.json()
    username = info.get("preferred_username")
    print("\nstep 3 (userinfo):       OK")
    print(f"  username:      {username}")
    print(f"  user_id:       {info.get('user_id')}")
    print(f"  org_id:        {info.get('organization_id')}")
    print(f"  name:          {info.get('name')}")

    if username != EXPECTED_USERNAME:
        print("\nFAIL: resolved username does not match")
        print(f"  expected: {EXPECTED_USERNAME}")
        print(f"  actual:   {username}")
        print("\n  raw userinfo response body:")
        print(r.text)
        sys.exit(1)

    print(f"\nPASS: token runs as {username}. Nothing written.")


if __name__ == "__main__":
    main()
