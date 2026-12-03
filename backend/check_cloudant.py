import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv('.env')
from ibmcloudant.cloudant_v1 import CloudantV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from app.core.config import settings

auth = IAMAuthenticator(settings.cloudant_apikey)
client = CloudantV1(authenticator=auth)
client.set_service_url(settings.cloudant_url)

for db in ['nutrimind_users','nutrimind_meals','nutrimind_diet_plans','nutrimind_chats']:
    info = client.get_database_information(db=db).get_result()
    count = info['doc_count']
    print(db + ': ' + str(count) + ' documents')
