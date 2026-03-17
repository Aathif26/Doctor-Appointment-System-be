from langdetect import detect, DetectorFactory

DetectorFactory.seed = 42

test_cases = [
    ("I want to see a cardiologist tomorrow",           "en", "English booking"),
    ("நான் நாளை இதய மருத்துவரை பார்க்க விரும்புகிறேன்","ta", "Tamil booking"),
    ("मुझे कल एक हृदय रोग विशेषज्ञ से मिलना है",       "hi", "Hindi booking"),
    ("నాకు రేపు హృదయ వైద్యుడిని కలవాలి",               "te", "Telugu booking"),
    ("APT-A3F9B2",                                     "en", "Booking ID → en"),
    ("Yes",                                            "en", "Short → en"),
    ("10am",                                           "en", "Time → en"),
]

print("\n" + "="*55)
print("LANGUAGE DETECTION TEST")
print("="*55)

passed = 0
failed = 0

for text, expected, description in test_cases:
    try:
        detected = "en" if len(text.strip()) < 10 else detect(text)
        if detected not in ["en","ta","hi","te","ml","kn","bn","mr"]:
            detected = "en"
    except Exception:
        detected = "en"

    status = "✅ PASS" if detected == expected else "❌ FAIL"
    passed += 1 if detected == expected else 0
    failed += 0 if detected == expected else 1

    print(f"\n{status} | {description}")
    print(f"  Input    : '{text[:55]}'")
    print(f"  Expected : {expected} | Detected: {detected}")

print(f"\n{'='*55}")
print(f"RESULT: {passed} passed, {failed} failed")
print("="*55)