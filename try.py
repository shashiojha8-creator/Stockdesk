import os, pymongo
from tracker import load_dotenv_if_present
load_dotenv_if_present()
c = pymongo.MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=8000)
print(c.admin.command("ping"))
