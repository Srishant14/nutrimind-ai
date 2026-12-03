"""Test IBM Cloudant connection with real credentials."""
import sys
sys.path.insert(0, '.')

# Load .env
from dotenv import load_dotenv
load_dotenv('.env')

from app.core.config import settings
print(f"Cloudant configured: {settings.cloudant_configured}")
print(f"Cloudant URL: {settings.cloudant_url}")

try:
    from ibmcloudant.cloudant_v1 import CloudantV1
    from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

    auth = IAMAuthenticator(settings.cloudant_apikey)
    client = CloudantV1(authenticator=auth)
    client.set_service_url(settings.cloudant_url)

    # Test: get server info
    info = client.get_server_information().get_result()
    print(f"\n✅ Cloudant CONNECTED!")
    print(f"   Version: {info.get('version', 'unknown')}")
    print(f"   CouchDB: {info.get('couchdb', 'unknown')}")

    # List existing databases
    dbs = client.get_all_dbs().get_result()
    print(f"   Existing databases: {dbs}")

    # Create required databases
    required_dbs = ['nutrimind_users', 'nutrimind_meals', 'nutrimind_diet_plans', 'nutrimind_chats']
    for db_name in required_dbs:
        if db_name not in dbs:
            client.put_database(db=db_name).get_result()
            print(f"   Created database: {db_name}")
        else:
            print(f"   Database exists: {db_name}")

    # Test write
    test_doc = {'_id': 'connection_test', 'type': 'test', 'app': 'nutrimind'}
    try:
        client.put_document(db='nutrimind_users', doc_id='connection_test', document=test_doc).get_result()
        print("   ✅ Write test passed")
        # Clean up
        doc = client.get_document(db='nutrimind_users', doc_id='connection_test').get_result()
        client.delete_document(db='nutrimind_users', doc_id='connection_test', rev=doc['_rev'])
        print("   ✅ Read/Delete test passed")
    except Exception as e:
        print(f"   ⚠️  Write test: {e}")

except Exception as e:
    print(f"\n❌ Cloudant FAILED: {e}")
