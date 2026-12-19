import truststore
truststore.inject_into_ssl()
import requests, xml.etree.ElementTree as ET

url = "https://overturemaps-us-west-2.s3.amazonaws.com/"
params = {"list-type": "2", "prefix": "release/", "delimiter": "/"}
r = requests.get(url, params=params, timeout=60)
print("status:", r.status_code)
if r.status_code != 200:
    print(r.text[:400])
else:
    root = ET.fromstring(r.text)
    for el in root.iter():
        if el.tag.endswith("Prefix") and el.text and el.text != "release/":
            print(el.text)
