 1 from flask import Flask, request, jsonify
    2 import requests
    3 import os
    4
    5 app = Flask(__name__)
    6
    7 # Переменные окружения должны быть заданы в Vercel Settings
    8 PRODAMUS_API_KEY = os.getenv("PRODAMUS_API_KEY")
    9 QWEN_API_KEY = os.getenv("QWEN_API_KEY")
   10 PRODAMUS_BASE_URL = "https://api.xl.ru/api/v1"
   11 QWEN_API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
   12
   13 HEADERS_PRODAMUS = {
   14     "Authorization": f"Bearer {PRODAMUS_API_KEY}",
   15     "Content-Type": "application/json"
   16 }
   17
   18 HEADERS_QWEN = {
   19     "Authorization": f"Bearer {QWEN_API_KEY}",
   20     "Content-Type": "application/json"
   21 }
   22
   23 def call_qwen_api(message_text):
   24     payload = {
   25         "model": "qwen-turbo",
   26         "input": {
   27             "messages": [
   28                 {"role": "system", "content": "Ты - помощник техподдержки школы. Отвечай вежливо и кратко."},
   29                 {"role": "user", "content": message_text}
   30             ]
   31         },
   32         "parameters": {"result_format": "message"}
   33     }
   34     try:
   35         response = requests.post(QWEN_API_URL, headers=HEADERS_QWEN, json=payload)
   36         response.raise_for_status()
   37         return response.json().get("output", {}).get("choices", [{}])[0].get("message", {}).get("content")
   38     except Exception as e:
   39         print(f"Error calling Qwen API: {e}")
   40         return "Извините, сейчас я не могу ответить."
   41
   42 def send_prodamus_message(chat_channel_id, student_id, text):
   43     payload = {
   44         "chatChannelId": chat_channel_id,
   45         "studentId": student_id,
   46         "text": text
   47     }
   48     try:
   49         response = requests.post(f"{PRODAMUS_BASE_URL}/chat-channel/messages", headers=HEADERS_PRODAMUS,
      json=payload)
   50         response.raise_for_status()
   51         return True
   52     except Exception as e:
   53         print(f"Error sending Prodamus message: {e}")
   54         return False
   55
   56 # Vercel автоматически будет обращаться к этому файлу по адресу /api/webhook
   57 @app.route('/api/webhook', methods=['POST'])
   58 def webhook():
   59     data = request.json
   60     if not data:
   61         return jsonify({"status": "error", "message": "No JSON received"}), 400
   62
   63     chat_channel_id = data.get("chatChannelId")
   64     student_id = data.get("studentId")
   65     message_text = data.get("text")
   66
   67     if not chat_channel_id or not student_id or not message_text:
   68         return jsonify({"status": "error", "message": "Missing fields"}), 400
   69
   70     ai_response = call_qwen_api(message_text)
   71
   72     success = send_prodamus_message(chat_channel_id, student_id, ai_response)
   73
   74     if success:
   75         return jsonify({"status": "success"}), 200
   76     else:
   77         return jsonify({"status": "error", "message": "Failed to send to Prodamus"}), 500
   78
   79 # Для локального запуска:
   80 if __name__ == '__main__':
   81     app.run(debug=True)
