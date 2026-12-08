"""Юнит-тесты для judge.parse_ranking — запуск без pytest, через stdlib unittest.

Запуск из корня пакета reranker:
    python -m unittest discover -s reranker/tests -v
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

# Делаем src/ импортируемым при локальном запуске тестов
_THIS = Path(__file__).resolve()
_SRC = _THIS.parent.parent.parent  # проект/src
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

# Гарантируем что импорт reranker.judge не падает без env (load вызывается только в CF)
os.environ.setdefault("YC_FOLDER_ID", "test-folder")

from reranker import judge  # noqa: E402


class ParseRankingTests(unittest.TestCase):

    def test_clean_json(self):
        result = judge.parse_ranking('{"ranking": [3, 1, 2]}', n_expected=3)
        self.assertEqual(result, [3, 1, 2])

    def test_json_in_markdown_block(self):
        raw = 'Вот мой ответ:\n```json\n{"ranking": [2, 1, 3]}\n```'
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [2, 1, 3])

    def test_json_with_surrounding_text(self):
        raw = 'Проанализировав, {"ranking": [1, 3, 2]} — финальный порядок.'
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [1, 3, 2])

    def test_ranking_inside_text_fallback_noisy_numbers(self):
        # Числа среди текста без ключа "ranking" → парсер НЕ должен хватать любые числа
        raw = "Лучше всего 3 потом 1 и 2 потому что..."
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertIsNone(result)

    def test_ranking_key_with_equals(self):
        raw = 'ranking = [3, 2, 1]'
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [3, 2, 1])

    def test_malformed_returns_none(self):
        self.assertIsNone(judge.parse_ranking("", n_expected=3))
        self.assertIsNone(judge.parse_ranking("не JSON вообще", n_expected=3))
        self.assertIsNone(judge.parse_ranking('{"wrong_key": [1, 2]}', n_expected=3))

    def test_out_of_range_ids_filtered(self):
        # ID > n_expected или <=0 отбрасываются, а валидные сохраняются
        raw = '{"ranking": [2, 5, 1, 0, 3]}'  # 5 и 0 выходят за диапазон 1..3
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [2, 1, 3])

    def test_duplicates_deduped(self):
        raw = '{"ranking": [1, 1, 2, 2, 3]}'
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [1, 2, 3])

    def test_missing_ids_appended(self):
        # Если модель вернула не все ID — недостающие дополняются в порядке возрастания
        raw = '{"ranking": [3]}'  # 1 и 2 пропущены
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertEqual(result, [3, 1, 2])

    def test_all_missing_returns_none(self):
        # Ни одного валидного ID — fall-through не имеет смысла
        raw = '{"ranking": [99, 100]}'
        result = judge.parse_ranking(raw, n_expected=3)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
