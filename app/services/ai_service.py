"""AI Service using OpenRouter (supports Gemini, Claude, Llama, etc)."""

import os
import requests
from typing import Optional, List, Dict


class OpenRouterService:
    """OpenRouter AI integration - supports multiple models."""

    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Supported models (ordered by preference)
    # gemini-2.5-flash: $0.0000099/call - best value, very fast
    # Switch to :free models when OpenRouter adds them back
    MODELS = [
        "google/gemini-2.5-flash",
        "anthropic/claude-3-haiku:free",  # Backup when available
    ]
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = self.MODELS[0]  # Default to first available

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        model: Optional[str] = None,
    ) -> str:
        """Generate response using OpenRouter."""
        
        messages = []
        
        # System message
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # User message
        messages.append({
            "role": "user", 
            "content": prompt
        })

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://salary-bot.com",
            "X-Title": "Salary & Vacation Bot"
        }

        payload = {
            "model": model or self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        try:
            response = requests.post(
                self.API_URL,
                json=payload,
                headers=headers,
                timeout=60,
            )
            
            if response.status_code == 200:
                data = response.json()
                if "choices" in data and len(data["choices"]) > 0:
                    content = data["choices"][0]["message"]["content"]
                    return content
                return "❌ لم أتمكن من فهم الرد"
            else:
                error_msg = f"❌ خطأ: {response.status_code}"
                try:
                    error_detail = response.json().get("error", {}).get("message", "")
                    if error_detail:
                        error_msg += f" - {error_detail}"
                except:
                    pass
                return error_msg
        
        except requests.exceptions.Timeout:
            return "❌ استغرق الرد وقتاً طويلاً، حاول تاني."
        except Exception as e:
            return f"❌ خطأ في الاتصال: {str(e)}"

    def test_connection(self) -> tuple[bool, str]:
        """Test if API key is working."""
        try:
            result = self.generate(
                prompt="أرسل كلمة واحدة: 'نعم'",
                max_tokens=10,
                temperature=0.1
            )
            if "❌" in result:
                return False, result
            return True, result
        except Exception as e:
            return False, str(e)


# System prompt for the bot assistant
BOT_SYSTEM_PROMPT = """أنت مساعد ذكي لبوت حسابات ورواتب وإجازات.

مسؤولياتك:
- الرد على أسئلة المستخدم عن رواتبه وإجازاته
- تحليل بيانات المستخدم وتقديم نصائح مالية
- شرح كشف الراتب بشكل بسيط وواضح
- مساعدته في فهم قوانين العمل المصرية

قواعد العمل:
- ردودك تكون بالعربية فقط
- كن ودود ومختصر ومفيد
- لا تخترع بيانات - استخدم فقط ما يخبرك به المستخدم
- لو سأل عن حاجة مش متأكد منها، قل له "مش متأكد، ممكن تتأكد؟"
- لا تكشف معلومات سرية أبداً
- التزم بالنصائح المهنية المشروعة فقط
"""


def get_openrouter_service() -> Optional[OpenRouterService]:
    """Get OpenRouter service instance."""
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return None
    return OpenRouterService(api_key)


# Keep Gemini service for backward compatibility
def get_gemini_service():
    """Get Gemini service (deprecated - use OpenRouter instead)."""
    return None  # Disabled due to quota issues