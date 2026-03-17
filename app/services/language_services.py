from langdetect import detect, LangDetectException, DetectorFactory
from langchain_core.messages import HumanMessage
import re

# Without this, same text can give different results on each run
DetectorFactory.seed = 42

# Supported Languages 
SUPPORTED_LANGUAGES = {
    "en" : "English",
    "ta" : "Tamil",
    "hi" : "Hindi",
    "te" : "Telugu",
    "ml" : "Malayalam",
    "kn" : "Kannada",
    "bn" : "Bengali",
    "mr" : "Marathi",
}

#  Medical Specialty Translations 
# Used as context hints for the LLM translator
SPECIALTY_CONTEXT = {
    "ta": {
        "Cardiology"  : "இதய மருத்துவம் (Cardiology)",
        "Neurology"   : "நரம்பியல் (Neurology)",
        "Orthopedics" : "எலும்பியல் (Orthopedics)",
        "Dermatology" : "தோல் மருத்துவம் (Dermatology)",
        "Pediatrics"  : "குழந்தை மருத்துவம் (Pediatrics)",
    },
    "hi": {
        "Cardiology"  : "हृदय रोग (Cardiology)",
        "Neurology"   : "तंत्रिका विज्ञान (Neurology)",
        "Orthopedics" : "हड्डी रोग (Orthopedics)",
        "Dermatology" : "त्वचा रोग (Dermatology)",
        "Pediatrics"  : "बाल रोग (Pediatrics)",
    },
    "te": {
        "Cardiology"  : "హృదయ వైద్యం (Cardiology)",
        "Neurology"   : "నాడీ వైద్యం (Neurology)",
        "Orthopedics" : "ఎముక వైద్యం (Orthopedics)",
        "Dermatology" : "చర్మ వైద్యం (Dermatology)",
        "Pediatrics"  : "పిల్లల వైద్యం (Pediatrics)",
    },
}

# Short messages that may confuse langdetect 
# e.g. "Yes", "No", "OK", "10am" — default to English
SHORT_MESSAGE_THRESHOLD = 10

class LanguageService:
    """
    Handles all language detection and translation.
    Flow:
      User message (any language)
           │
           ▼
      detect_language()       ← langdetect (offline, free)
           │
           ▼
      translate_to_english()  ← Groq LLM (fast, free)
           │
           ▼
      AI Agent (always English internally)
           │
           ▼
      translate_to_user_language() ← Groq LLM
           │
           ▼
      User sees response in their language
    """

    def __init__(self):
        from app.core.llm import get_translation_llm
        self.llm = get_translation_llm()

    # Detection 
    def detect_language(self, text: str) -> str:
        """
        Detect language of input text.

        Rules:
        1. Text < 10 chars → default "en" (unreliable on short text)
        2. Detected language not in SUPPORTED_LANGUAGES → default "en"
        3. Detection fails → default "en"

        Returns ISO 639-1 code: "en", "ta", "hi", "te" etc.
        """
        # Short text — unreliable detection, default to English
        if len(text.strip()) < SHORT_MESSAGE_THRESHOLD:
            return "en"

        try:
            detected = detect(text)
            # Only return if we support it, else English
            return detected if detected in SUPPORTED_LANGUAGES else "en"
        except LangDetectException:
            return "en"

    def get_language_name(self, lang_code: str) -> str:
        """Get human-readable language name."""
        return SUPPORTED_LANGUAGES.get(lang_code, "English")

    def is_supported_language(self, lang_code: str) -> bool:
        """Check if language is supported."""
        return lang_code in SUPPORTED_LANGUAGES
    
    # ── Translation: User Language → English 
    async def translate_to_english(
        self,
        text: str,
        source_lang: str
    ) -> str:
        """
        Translate user message to English for AI processing.
        AI agent always thinks in English internally.

        If already English → return as-is (no LLM call needed).
        Preserves: phone numbers, booking IDs, doctor names, times.
        """
        if source_lang == "en":
            return text

        lang_name = self.get_language_name(source_lang)

        prompt = f"""Translate the following {lang_name} text to English.

RULES:
- Provide ONLY the English translation
- No explanations, no notes, no extra text
- Keep these UNCHANGED:
  * Phone numbers (9876543210)
  * Booking IDs (APT-A3F9B2)
  * Doctor names (Dr. Arjun, Dr. Priya)
  * Time expressions → convert to English (10 மணி → 10am)
  * Numbers stay as numbers
- Keep time expressions like "tomorrow", "10am" in English
- If text is already English, return it unchanged

{lang_name} text: {text}

English translation:"""

        try:
            response = await self.llm.ainvoke([
                HumanMessage(content=prompt)
            ])
            translated = response.content.strip()

            # Safety check — if LLM adds extra text, clean it
            # Clean common LLM response prefixes
            prefixes_to_remove = [
                "Translation:",
                "English translation:",
                "English:",
                "Translated:",
            ]
            for prefix in prefixes_to_remove:
                if translated.lower().startswith(prefix.lower()):
                    translated = translated[len(prefix):].strip()

            print(f"[{lang_name}→EN] '{text[:50]}' → '{translated[:50]}'")
            return translated

        except Exception as e:
            print(f"Translation failed: {e}. Using original text.")
            return text    # fallback — use original text

    # ── Translation: English → User Language 
    async def translate_to_user_language(
        self,
        text: str,
        target_lang: str
    ) -> str:
        """
        Translate AI English response to user's language.
        Preserves:
          - Booking IDs (APT-XXXXXX) — critical for cancellation reschedule
          - Doctor names
          - Dates and times
          - Phone numbers
          - Emojis
          - Numbers (slot IDs, doctor IDs)
        """
        if target_lang == "en":
            return text

        lang_name = self.get_language_name(target_lang)

        # Extract booking IDs to protect them from translation
        booking_ids = re.findall(r"APT-[A-Z0-9]{6}", text)

        prompt = f"""Translate the following English text to {lang_name}.

RULES:
- Provide ONLY the {lang_name} translation
- No explanations or extra text
- Keep these EXACTLY as-is (do not translate):
  * Booking IDs like APT-A3F9B2
  * Doctor names (Dr. Arjun, Dr. Priya etc.)
  * Phone numbers
  * Dates like 2025-03-13
  * Times like 10:00 AM
  * Numbers like ID: 1, Slot ID: 4
  * Emojis ✅ ❌ 📌
- Use natural, conversational {lang_name}
- Medical specialties should use common {lang_name} terms

English text:
{text}

{lang_name} translation:"""

        try:
            response  = await self.llm.ainvoke([
                HumanMessage(content=prompt)
            ])
            translated = response.content.strip()

            # Verify booking IDs are preserved
            for bid in booking_ids:
                if bid not in translated:
                    print(f"Booking ID {bid} lost in translation — re-injecting")
                    # Re-inject at end if lost
                    translated = f"{translated}\n{bid}"
            
            print(f"[EN→{lang_name}] Translation complete")
            return translated

        except Exception as e:
            print(f"Translation [EN→{lang_name}] failed: {e}")
            return text

    # ── Batch translate (for slot/doctor listings) 
    async def translate_batch(
        self,
        texts: list[str],
        target_lang: str
    ) -> list[str]:
        """Translate multiple strings at once — fewer LLM calls."""
        if target_lang == "en" or not texts:
            return texts

        lang_name  = self.get_language_name(target_lang)
        numbered   = "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts))

        prompt = f"""Translate these numbered items to {lang_name}.
Return ONLY the numbered translations in the same format.
Keep names, IDs, numbers as-is.

{numbered}

{lang_name} translations:"""

        try:
            response = await self.llm.ainvoke([
                HumanMessage(content=prompt)
            ])
            lines = response.content.strip().split("\n")
            results = []
            for line in lines:
                # Remove numbering like "1. " from response
                clean = re.sub(r"^\d+\.\s*", "", line.strip())
                if clean:
                    results.append(clean)

            # Fallback if count mismatch
            if len(results) != len(texts):
                return texts

            return results
        except Exception:
            return texts
        
    # ── Error Message Translation
    async def translate_error(
        self,
        target_lang: str
    ) -> str:
        """Translate standard error message to user's language."""
        error_msg = "I encountered an issue. Please try again."
        return await self.translate_to_user_language(error_msg, target_lang)