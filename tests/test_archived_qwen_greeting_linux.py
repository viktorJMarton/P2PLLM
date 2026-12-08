import hashlib
import io
from pathlib import Path
import tempfile
import unittest

from tools import check_archived_qwen_greeting_linux as probe


class ArchivedGreetingProbeTest(unittest.TestCase):
    def test_summary_retains_only_digest_and_flags(self):
        chunks = [" egy kettő három " * 4, "<|im_", "end|>", "ignored"]
        result = probe.summarize(chunks)
        self.assertTrue(result["decoded_marker_seen"])
        self.assertTrue(result["pathological_repetition_flag"])
        self.assertEqual(result["max_repeated_word_trigram"], 4)
        self.assertEqual(result["coherence"], "not_rated")
        self.assertFalse(result["directive_or_protocol_fragment"])
        self.assertNotIn("egy", str(result))
        self.assertNotIn("ignored", str(result))

    def test_protocol_and_fragments_before_marker_are_visible(self):
        for text in ("Válasz /NO_THINK", "Válasz <think>", "Válasz <|im_start|>"):
            with self.subTest(text=text):
                self.assertTrue(probe.summarize([text])["directive_or_protocol_fragment"])

    def test_empty_before_marker_does_not_observe_a_reply(self):
        with self.assertRaises(probe.CheckError):
            probe.summarize(["   ", "<|endoftext|>"])

    def test_input_binding_rejects_mutation_and_link(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "probe"
            pin = (3, hashlib.sha256(b"abc").hexdigest())
            path.write_bytes(b"abc")
            self.assertEqual(probe.checked_file(path, pin), pin[1])
            disguised = path.with_name("disguised")
            disguised.symlink_to(path)
            with self.assertRaises(probe.CheckError):
                probe.checked_file(disguised, pin)
            path.write_bytes(b"abd")
            with self.assertRaises(probe.CheckError):
                probe.checked_file(path, pin)

    def test_native_log_filter_accepts_only_bounded_allowlisted_messages(self):
        logs = io.BytesIO(
            b"prefix [method.cpp:822] Missing operator: [9] llama::update_cache.out\n"
            b"Hogy vagy?\n"
            b"prefix [method.cpp:822] Missing operator: [9] llama::not_a_known_operator.out\n"
            + b"X" * 550
            + b"[method.cpp:822] Missing operator: [9] llama::custom_sdpa.out\n"
            + b"prefix [method.cpp:822] Missing operator: [9] llama::update_cache.out\r\n"
        )
        missing = set()
        probe.reduce_native_logs(logs, missing)
        self.assertEqual(missing, {"llama::update_cache.out"})

    def test_public_greeting_binds_exact_framing(self):
        self.assertEqual(probe.text_digest(probe.rendered_greeting(probe.ROOT)), probe.PROMPT_HASH)


if __name__ == "__main__":
    unittest.main()
