import truststore
truststore.inject_into_ssl()
import os, requests

key = os.environ.get("CENSUS_API_KEY")
if not key:
    raise SystemExit("CENSUS_API_KEY is not set in this terminal")

url = "https://api.census.gov/data/2023/acs/acs5"
params = {"get": "NAME", "for": "block group:*", "in": "state:48 county:453", "key": key}
r = requests.get(url, params=params, timeout=60)
print("status:", r.status_code)
try:
    data = r.json()
    print(len(data) - 1, "block groups in Travis County (2023 ACS 5-year geography)")
    print("example:", data[1])
except Exception:
    print("not JSON; first 300 characters of the reply:")
    print(r.text[:300])
