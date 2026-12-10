import requests


url = "https://commonsbusiness.parliament.uk/Document/109479/Html?subType=Standard"

response = requests.get(url)

print("Status code:", response.status_code)
print("Final URL:", response.url)
print()
print(response.text[:500])