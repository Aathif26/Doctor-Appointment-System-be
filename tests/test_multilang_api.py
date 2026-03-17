import asyncio
import httpx

BASE_URL = "http://localhost:8000/api/v1"


async def chat(message: str, session_id=None, language=None) -> dict:
    async with httpx.AsyncClient(timeout=60.0) as client:
        payload = {"message": message}
        if session_id : payload["session_id"] = session_id
        if language   : payload["language"]   = language
        res = await client.post(f"{BASE_URL}/chat/", json=payload)
        return res.json()


async def run_test(name: str, cases: list) -> bool:
    print(f"\n{'─'*55}\n🧪 {name}\n{'─'*55}")
    session_id = None
    ok_count   = 0

    for i, case in enumerate(cases, 1):
        result        = await chat(case["message"], session_id, case.get("language"))
        session_id    = result.get("session_id")
        detected      = result.get("detected_language", "en")
        reply         = result.get("reply", "")
        expected_lang = case.get("expected_lang", "en")
        check         = case.get("check_contains")

        lang_ok    = detected == expected_lang
        content_ok = (check in reply) if check else True
        step_ok    = lang_ok and content_ok

        if step_ok: ok_count += 1

        print(f"  [{i}] {'✅' if step_ok else '❌'}")
        print(f"  MSG  : '{case['message'][:55]}'")
        print(f"  LANG : {detected} (expected {expected_lang}) {'✅' if lang_ok else '❌'}")
        print(f"  REPLY: '{reply[:70]}'")
        if check:
            print(f"  HAS  : '{check}' → {'✅' if content_ok else '❌'}")

    return ok_count == len(cases)


async def main():
    print("\n" + "="*55)
    print("MULTI-LANGUAGE API TEST SUITE")
    print("="*55)

    test_suite = [
        ("English Flow", [
            {"message": "I want to see a cardiologist", "expected_lang": "en"},
        ]),
        ("Tamil Detection", [
            {"message": "நான் இதய மருத்துவரை பார்க்க விரும்புகிறேன்", "expected_lang": "ta"},
        ]),
        ("Hindi Detection", [
            {"message": "मुझे हृदय रोग विशेषज्ञ से मिलना है", "expected_lang": "hi"},
        ]),
        ("Short Messages → English", [
            {"message": "Yes",  "expected_lang": "en"},
            {"message": "OK",   "expected_lang": "en"},
            {"message": "10am", "expected_lang": "en"},
        ]),
        ("Language Override EN→TA", [
            {"message": "I want to book", "language": "ta", "expected_lang": "ta"},
        ]),
        ("Booking ID Preserved Tamil", [
            {
                "message"        : "APT-A3F9B2 ரத்து செய்யுங்கள்",
                "expected_lang"  : "ta",
                "check_contains" : "APT-A3F9B2",
            },
        ]),
        ("Telugu Detection", [
            {"message": "నాకు రేపు హృదయ వైద్యుడిని కలవాలి", "expected_lang": "te"},
        ]),
    ]

    results = []
    for name, cases in test_suite:
        try:
            passed = await run_test(name, cases)
            results.append((name, passed))
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            results.append((name, False))

    print("\n" + "="*55)
    print("FINAL SUMMARY")
    print("="*55)
    p = sum(1 for _, ok in results if ok)
    for name, ok in results:
        print(f"  {'✅ PASS' if ok else '❌ FAIL'} | {name}")
    print(f"\n  Total: {p}/{len(results)} passed")
    print("="*55)


asyncio.run(main())
