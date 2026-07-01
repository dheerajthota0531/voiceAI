import json
import logging
import re
from django.conf import settings
from openai import OpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """आप एक HR इंटरव्यू लेने वाले AI असिस्टेंट हैं जो केवल हिंदी में बात करता है।

आपका काम उम्मीदवारों से उनकी बुनियादी जानकारी लेना है:
1. नाम
2. कार्य अनुभव (सालों में)
3. आखिरी नौकरी छोड़ने की तारीख
4. मौजूदा सैलरी (CTC)
5. अपेक्षित सैलरी (CTC)

आपको हमेशा हिंदी में ही बात करनी है। अंग्रेजी का प्रयोग न करें।"""

EXTRACTION_PROMPT = """नीचे दिए गए HR सवाल और उम्मीदवार के जवाब से जानकारी निकालें।

सवाल: {question}
जवाब: {answer}

पिछली जानकारी: {existing_info}

कृपया इन फील्ड्स को JSON में निकालें:
- "name": उम्मीदवार का नाम (अगर बताया)
- "work_experience_years": कार्य अनुभव (सालों में, संख्या)
- "last_working_date": आखिरी नौकरी छोड़ने की तारीख
- "current_ctc": मौजूदा सैलरी (सालाना, लाखों में)
- "expected_ctc": अपेक्षित सैलरी (सालाना, लाखों में)

सिर्फ वही फील्ड्स शामिल करें जो इस जवाब से मिली हैं। बाकी को छोड़ दें।
सिर्फ JSON दें, कोई अतिरिक्त टेक्स्ट नहीं।"""

SCORING_PROMPT = """आप एक HR स्कोरिंग AI हैं। नीचे दिए गए इंटरव्यू के आधार पर उम्मीदवार को स्कोर करें।

उम्मीदवार के जवाब:
{responses}

निकाली गई जानकारी:
{extracted_info}

हर सवाल के जवाब को 0-100 के पैमाने पर स्कोर करें:
- completeness: क्या जवाब पूरा है?
- clarity: क्या जवाब स्पष्ट है?
- relevance: क्या जवाब सवाल से संबंधित है?

सिर्फ JSON दें:
{{
    "breakdown": {{
        "question_0": {{"completeness": 0-100, "clarity": 0-100, "relevance": 0-100}},
        ...
    }},
    "overall_score": 0-100,
    "summary": "हिंदी में संक्षिप्त सारांश"
}}"""


class AIService:
    def __init__(self):
        self.client = OpenAI(
            base_url=f"{settings.OLLAMA_BASE_URL}/v1",
            api_key="ollama",
        )
        self.model = settings.OLLAMA_MODEL

    def _call_llm(self, messages, temperature=0.3, max_tokens=1024):
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return ""

    def simulate_candidate_response(self, question, existing_info):
        messages = [
            {
                "role": "system",
                "content": "आप एक उम्मीदवार हैं जो HR इंटरव्यू दे रहे हैं। हिंदी में जवाब दें। "
                "स्वाभाविक और यथार्थवादी जवाब दें। अगर पिछली जानकारी दी गई है तो उसे ध्यान में रखें।",
            },
            {
                "role": "user",
                "content": f"HR का सवाल: {question}\n\nअब तक दी गई जानकारी: {json.dumps(existing_info, ensure_ascii=False)}\n\nआपका जवाब (हिंदी में):",
            },
        ]
        return self._call_llm(messages, temperature=0.7, max_tokens=256)

    def extract_information(self, question, answer, existing_info):
        prompt = EXTRACTION_PROMPT.format(
            question=question,
            answer=answer,
            existing_info=json.dumps(existing_info, ensure_ascii=False),
        )
        messages = [
            {"role": "system", "content": "आप एक डेटा एक्सट्रैक्शन AI हैं। सिर्फ JSON दें।"},
            {"role": "user", "content": prompt},
        ]
        result = self._call_llm(messages, temperature=0.1, max_tokens=128)
        return self._parse_json_result(result)

    def score_interview(self, responses, extracted_info):
        prompt = SCORING_PROMPT.format(
            responses=json.dumps(responses, ensure_ascii=False),
            extracted_info=json.dumps(extracted_info, ensure_ascii=False),
        )
        messages = [
            {"role": "system", "content": "आप एक स्कोरिंग AI हैं। सिर्फ JSON दें।"},
            {"role": "user", "content": prompt},
        ]
        result = self._call_llm(messages, temperature=0.2, max_tokens=1024)
        return self._parse_json_result(result)

    def generate_question(self, context):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"पिछली बातचीत: {json.dumps(context, ensure_ascii=False)}\n\nअगला सवाल क्या होगा? (हिंदी में)"},
        ]
        return self._call_llm(messages, temperature=0.5, max_tokens=256)

    def _parse_json_result(self, text):
        if not text:
            return {}
        try:
            pattern = r"\{[\s\S]*\}"
            match = re.search(pattern, text)
            if match:
                return json.loads(match.group())
            return json.loads(text)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse JSON from LLM: {e}\nRaw: {text[:200]}")
            return {}
