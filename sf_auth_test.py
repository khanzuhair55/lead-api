"""Phase 1 handshake test: auth to Salesforce and Airtable, prove both work.

No sync logic here — just a trivial authenticated call to each side, with a
PASS/FAIL summary. See SF_CLIENT_ID / SF_CLIENT_SECRET / SF_LOGIN_URL /
AIRTABLE_TOKEN / AIRTABLE_BASE_ID in .env.
"""

import os

import requests
from dotenv import load_dotenv
from pyairtable import Api as AirtableApi

load_dotenv()

SF_CLIENT_ID = os.environ["SF_CLIENT_ID"]
SF_CLIENT_SECRET = os.environ["SF_CLIENT_SECRET"]
SF_LOGIN_URL = os.environ["SF_LOGIN_URL"].rstrip("/")
AIRTABLE_TOKEN = os.environ["AIRTABLE_TOKEN"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]

SF_API_VERSION = "v61.0"


def sf_authenticate():
    r = requests.post(
        f"{SF_LOGIN_URL}/services/oauth2/token",
        data={
            "grant_type": "client_credentials",
            "client_id": SF_CLIENT_ID,
            "client_secret": SF_CLIENT_SECRET,
        },
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    return body["access_token"], body["instance_url"]


def sf_test_call():
    access_token, instance_url = sf_authenticate()
    url = f"{instance_url}/services/data/{SF_API_VERSION}/"
    r = requests.get(url, headers={"Authorization": f"Bearer {access_token}"}, timeout=30)
    if r.status_code == 401:
        access_token, instance_url = sf_authenticate()
        r = requests.get(url, headers={"Authorization": f"Bearer {access_token}"}, timeout=30)
    r.raise_for_status()
    return instance_url


def airtable_test_call():
    api = AirtableApi(AIRTABLE_TOKEN)
    schema = api.base(AIRTABLE_BASE_ID).schema()
    return [t.name for t in schema.tables]


def main():
    try:
        instance_url = sf_test_call()
        print(f"Salesforce: PASS (instance_url={instance_url})")
    except Exception as e:
        print(f"Salesforce: FAIL ({e})")

    try:
        tables = airtable_test_call()
        print(f"Airtable: PASS (tables: {', '.join(tables)})")
    except Exception as e:
        print(f"Airtable: FAIL ({e})")


if __name__ == "__main__":
    main()
