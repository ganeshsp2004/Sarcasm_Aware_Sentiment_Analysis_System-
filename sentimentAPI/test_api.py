import requests

url = "http://127.0.0.1:5555/analyze"
data = {"message": "The camera quality is terrible could be improved upon and better processors could have been used for this price point. "}

response = requests.post(url, json=data)
print(response.json())
