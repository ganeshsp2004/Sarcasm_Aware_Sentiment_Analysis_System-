from flask import Flask, request, jsonify
from transformers import pipeline

# Initialize the sentiment analysis model
specific_model = pipeline(model="LiYuan/amazon-review-sentiment-analysis")

# Initialize the Flask application
app = Flask(__name__)

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        # Get the JSON data from the request
        data = request.get_json()
        message = data['message']
        print("Message received:", message)

        # Run the sentiment analysis model
        result = specific_model(message)

        # Find the label with the highest score
        highest_score = max(result, key=lambda x: x['score'])
        label = highest_score['label']
        score = highest_score['score']

        # Return the result as a JSON response
        return jsonify({"label": label, "score": score}), 200

    except Exception as e:
        # Return an error response if something goes wrong
        return jsonify({"error": str(e)}), 400

# Health check/home route
@app.route("/")
def home():
    return "✅ Sentiment API is running!"

if __name__ == '__main__':
    # Run the Flask app on 127.0.0.1:5555
    app.run(host='127.0.0.1', port=5555, debug=True)
