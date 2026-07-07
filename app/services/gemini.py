"""AI Service using Google Gemini."""

import os
import requests
from typing import Optional


class GeminiService:
    """Google Gemini AI integration."""

    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    
    def __init__(self, api_key: str):
        self.api_key = api_key

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """Generate response from Gemini."""
        
        # Build contents
        contents = []
        if system_prompt:
            contents.append({
                "parts": [{"text": system_prompt}],
                "role": "model"
            })
        contents.append({
            "parts": [{"text": prompt}],
            "role": "user"
        })

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}],
                "role": "model"
            }

        url = f"{self.API_URL}?key={self.api_key}"
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
            
            if response.status_code == 200:
                data = response.json()
                if "candidates" in data and len(data["candidates"]) > 0:
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return text
                return "❌ لم أتمكن من فهم الرد"
            else:
                return f"❌ خطأ: {response.status_code} - {response.text}"
        
        except Exception as e:
            return f"❌ خطأ في الاتصال: {str(e)}"


# System prompt for the bot assistant
BOT_SYSTEM_PROMPT = """أنت مساعد ذكي لبوت حسابات ورواتب وإجازات.
مسؤولياتك:
- الرد على أسئلة المستخدم عن رواتبه وإجازاته
- تحليل بيانات المستخدم وتقديم نصائح
- شرح كشف الراتب بشكل بسيط
- مساعدته في فهم قوانين العمل

 Rules:
- ردودك تكون بالعربية
- كن ودود ومختصر
- لا تخترع بيانات - استخدم فقط ما يخبرك به المستخدم
- لو سأل عن حاجة مش متأكد منها، قل له "مش متأكد، ممكن تتأكد؟"
"""


def get_gemini_service() -> Optional[GeminiService]:
    """Get Gemini service instance."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    return GeminiService(api_key)