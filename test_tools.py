from tools import capture_and_analyze
import pprint
import sys

def test_capture_and_analyze():
    print("[🔍] Running capture_and_analyze tool...")

    try:
        result = capture_and_analyze()
        print("[✅] Tool executed successfully.\n")
        pprint.pprint(result)

        # Final checks for legacy agent format
        assert isinstance(result, dict), "Output is not a dictionary"
        assert "extracted_text" in result, "Missing 'extracted_text'"
        assert "is_generated" in result, "Missing 'is_generated'"
        assert "perplexity" in result, "Missing 'perplexity'"
        assert "decision" in result, "Missing 'decision'"
        assert "confidence" in result, "Missing 'confidence'"
        assert "reason" in result, "Missing 'reason'"

        print("\n[✔] All checks passed.")

    except AssertionError as ae:
        print(f"[❌] Assertion failed: {ae}")
        sys.exit(1)
    except Exception as e:
        print(f"[❌] Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_capture_and_analyze()
