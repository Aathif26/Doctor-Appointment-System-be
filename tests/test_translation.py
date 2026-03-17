import asyncio, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.language_services import LanguageService


async def run():
    service = LanguageService()

    tests = [
        ("நான் இதய மருத்துவரை பார்க்க விரும்புகிறேன்", "ta", "to_en", "Tamil→EN"),
        ("மருத்துவரை ரத்து செய்யுங்கள் APT-A3F9B2",     "ta", "to_en", "Tamil cancel→EN"),
        ("मुझे हृदय रोग विशेषज्ञ से मिलना है",           "hi", "to_en", "Hindi→EN"),
        ("Found 2 cardiologists. Which do you prefer?",  "ta", "to_ta", "EN→Tamil"),
        ("✅ Booked! Booking ID: APT-A3F9B2",             "ta", "to_ta", "EN→Tamil (with ID)"),
        ("✅ Booked! Booking ID: APT-X7K2P1",             "hi", "to_hi", "EN→Hindi (with ID)"),
    ]

    print("\n" + "="*55)
    print("TRANSLATION TEST")
    print("="*55)

    passed = 0

    for text, lang, direction, desc in tests:
        print(f"\n📋 {desc}")
        print(f"   Input : '{text[:60]}'")

        try:
            if direction == "to_en":
                result   = await service.translate_to_english(text, lang)
                is_ascii = all(ord(c) < 256 for c in result)
                ok       = bool(result.strip()) and is_ascii
            else:
                target = "ta" if direction == "to_ta" else "hi"
                result = await service.translate_to_user_language(text, target)
                ids_in = re.findall(r"APT-[A-Z0-9]{6}", text)
                ok     = bool(result.strip()) and all(b in result for b in ids_in)

            print(f"   Output: '{result[:60]}'")
            print(f"   {'✅ PASS' if ok else '❌ FAIL'}")
            if ok:
                passed += 1

        except Exception as e:
            print(f"   ❌ ERROR: {e}")

    print(f"\n{'='*55}")
    print(f"RESULT: {passed}/{len(tests)} passed")
    print("="*55)


asyncio.run(run())