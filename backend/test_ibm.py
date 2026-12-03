"""Test IBM Cloudant and watsonx.ai connections."""
import sys, os
sys.path.insert(0, '.')
os.environ['PYTHONIOENCODING'] = 'utf-8'

from dotenv import load_dotenv
load_dotenv('.env')

from app.core.config import settings

# ── Cloudant ──────────────────────────────────────────────
print("=== IBM Cloudant ===")
print(f"URL: {settings.cloudant_url}")
print(f"Key: ...{settings.cloudant_apikey[-8:]}")

try:
    from ibmcloudant.cloudant_v1 import CloudantV1
    from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

    auth = IAMAuthenticator(settings.cloudant_apikey)
    client = CloudantV1(authenticator=auth)
    client.set_service_url(settings.cloudant_url)

    info = client.get_server_information().get_result()
    print(f"CONNECTED - CouchDB {info.get('version','?')}")

    dbs_result = client.get_all_dbs().get_result()
    print(f"Existing DBs: {dbs_result}")

    required = ['nutrimind_users', 'nutrimind_meals', 'nutrimind_diet_plans', 'nutrimind_chats']
    for db in required:
        if db not in dbs_result:
            client.put_database(db=db).get_result()
            print(f"  Created: {db}")
        else:
            print(f"  Already exists: {db}")

    # Quick write/read/delete test
    test_doc = {'_id': 'conn_test', 'app': 'nutrimind'}
    client.put_document(db='nutrimind_users', doc_id='conn_test', document=test_doc).get_result()
    fetched = client.get_document(db='nutrimind_users', doc_id='conn_test').get_result()
    client.delete_document(db='nutrimind_users', doc_id='conn_test', rev=fetched['_rev'])
    print("Write/Read/Delete test: PASSED")

except Exception as e:
    print(f"FAILED: {e}")

# ── watsonx.ai ────────────────────────────────────────────
print("\n=== IBM watsonx.ai ===")
print(f"URL: {settings.ibm_watsonx_url}")
print(f"Project: {settings.ibm_watsonx_project_id[:12]}...")
print(f"Key: ...{settings.ibm_watsonx_api_key[-8:]}")
print(f"Model: {settings.ibm_granite_model_id}")

try:
    from ibm_watsonx_ai import APIClient, Credentials
    creds = Credentials(url=settings.ibm_watsonx_url, api_key=settings.ibm_watsonx_api_key)
    wx_client = APIClient(credentials=creds, project_id=settings.ibm_watsonx_project_id)

    from ibm_watsonx_ai.foundation_models import ModelInference
    model = ModelInference(model_id=settings.ibm_granite_model_id, api_client=wx_client)

    result = model.generate_text(
        prompt="In one sentence, what is the protein content of paneer per 100g?",
        params={"max_new_tokens": 60, "temperature": 0.1}
    )
    print(f"CONNECTED - Response: {result}")

except Exception as e:
    print(f"FAILED: {type(e).__name__}: {e}")
    # Check if it's an auth error vs wrong key type
    if "gsk_" in settings.ibm_watsonx_api_key:
        print("NOTE: Key starts with 'gsk_' — this is a Groq API key, not an IBM Cloud key.")
        print("      Get an IBM Cloud API key at: https://cloud.ibm.com/iam/apikeys")
