"""#78 stage 3 root cause (D05 #4/#5): on a definition line the target expression is the defined term."""
import offline_guard  # noqa: F401
import unittest

import active_worker as aw
import place_write as w


class DefinitionTarget(unittest.TestCase):
    def test_rule_in_both_extract_prompts(self):
        for text in (aw.PROMPTS['extract'], w.JUDGE_TASK):
            self.assertIn('정의되는 용어가 target_expression이다', text)
        self.assertEqual(aw.PROMPT_VERSION, 'active-worker-prompt/16')


if __name__ == '__main__':
    unittest.main()
